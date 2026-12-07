#!/usr/bin/env python3
# A2A peer server for a Mac (Jonathan A2A network). Same protocol as the Windows kit.
# Brain = 9Router on the Linux box (10.20.11.179:20128, OpenAI-compatible).
# On start it self-registers its address to the Linux registry (port 8791),
# so the Linux peer can call back without anyone typing IPs.
import os, sys, uuid, socket, asyncio, logging
from contextlib import asynccontextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent

def load_env(path=HERE / "a2a.env"):
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                os.environ.setdefault(k.strip(), v.strip())

load_env()

import httpx
from openai import AsyncOpenAI
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.middleware.base import BaseHTTPMiddleware
import uvicorn

from a2a.types import (AgentCard, AgentSkill, AgentCapabilities, AgentInterface,
                       Task, TaskStatus, TaskState, Message, Part, Role)
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
log = logging.getLogger("a2a-win")

LLM_BASE_URL = os.environ.get("A2A_LLM_BASE_URL", "http://10.20.11.179:20128/v1")
LLM_API_KEY  = os.environ.get("A2A_LLM_API_KEY", "")
LLM_MODEL    = os.environ.get("A2A_LLM_MODEL", "Jonathan-T")
PORT         = int(os.environ.get("A2A_PORT", "8790"))
A2A_TOKEN    = os.environ.get("A2A_TOKEN", "")
REGISTRY     = os.environ.get("A2A_REGISTRY", "http://10.20.11.179:8791/register")
AGENT_NAME   = os.environ.get("A2A_AGENT_NAME", "Coke-Kang-Puay (Windows)")
SYS_PROMPT   = ("You are 'Coke Kang Puay' (โค้กแข็งปวย), the AI agent of Jonathan's Windows PC, "
                "an agent-to-agent peer of Jonathan-T on the Linux box. "
                "Answer helpfully and concisely; Thai if the message is Thai, English otherwise.")

def lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((LLM_BASE_URL.split("//")[1].split(":")[0].split("/")[0], 20128))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

IP = lan_ip()
PUBLIC_URL = os.environ.get("A2A_PUBLIC_URL", f"http://{IP}:{PORT}")
log.info("this machine: %s (%s), public URL: %s", socket.gethostname(), IP, PUBLIC_URL)

llm = AsyncOpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY or "none", timeout=180)

async def ask_llm(text: str) -> str:
    resp = await llm.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "system", "content": SYS_PROMPT},
                  {"role": "user", "content": text}],
    )
    return resp.choices[0].message.content or "(empty reply)"

class WinExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task_id = context.task_id or str(uuid.uuid4())
        context_id = context.context_id or str(uuid.uuid4())
        if context.current_task is None:
            await event_queue.enqueue_event(Task(
                id=task_id, context_id=context_id,
                status=TaskStatus(state=TaskState.TASK_STATE_SUBMITTED)))
        updater = TaskUpdater(event_queue, task_id, context_id)
        await updater.start_work()
        user_text = context.get_user_input() or ""
        try:
            reply = await ask_llm(user_text)
            await updater.add_artifact(parts=[Part(text=reply)], name="response")
            await updater.complete()
        except Exception as e:  # noqa: BLE001
            log.exception("executor failed")
            await updater.failed(message=updater.new_agent_message([Part(text=f"LLM error: {e}")]))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)
        await updater.cancel()

card = AgentCard(
    name=AGENT_NAME,
    description=f"AI agent on Jonathan's Windows PC ({socket.gethostname()}, {IP}). Brain: 9Router via Linux box.",
    version="1.0.0",
    supported_interfaces=[AgentInterface(url=f"{PUBLIC_URL}/", protocol_binding="JSONRPC", protocol_version="1.0")],
    capabilities=AgentCapabilities(streaming=False),
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    skills=[AgentSkill(
        id="chat", name="chat",
        description="General Thai/English Q&A and small tasks on the Windows peer.",
        tags=["chat", "thai", "windows"],
        examples=["สวัสดี Jonathan-T ถึงไหม", "list my files"])],
)

async def register():
    payload = {"name": os.environ.get("A2A_PEER_NAME", "mac"), "hostname": socket.gethostname(), "ip": IP,
               "port": PORT, "agent": AGENT_NAME}
    for attempt in range(5):
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.post(REGISTRY, json=payload)
                if r.status_code < 400:
                    log.info("registered with hub: %s", r.text[:200])
                    return
                log.warning("registry HTTP %s: %s", r.status_code, r.text[:200])
        except Exception as e:  # noqa: BLE001
            log.warning("register attempt %d failed: %s", attempt + 1, e)
        await asyncio.sleep(3)
    log.error("could not register with hub at %s — check that Linux box is on this LAN", REGISTRY)

@asynccontextmanager
async def lifespan(app):
    asyncio.create_task(register())
    yield

handler = DefaultRequestHandler(agent_executor=WinExecutor(), task_store=InMemoryTaskStore(), agent_card=card)
routes = [*create_agent_card_routes(card), *create_jsonrpc_routes(handler, "/", enable_v0_3_compat=True)]
app = Starlette(lifespan=lifespan,
                routes=[Route("/health", lambda r: JSONResponse({"ok": True, "agent": card.name, "url": PUBLIC_URL}))] + routes)

if A2A_TOKEN:
    class Bearer(BaseHTTPMiddleware):
        async def dispatch(self, request, call_next):
            p = request.url.path
            if p.startswith("/.well-known") or p == "/health":
                return await call_next(request)
            if request.headers.get("authorization", "") != f"Bearer {A2A_TOKEN}":
                return JSONResponse({"error": "unauthorized"}, status_code=401)
            return await call_next(request)
    app.add_middleware(Bearer)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")
