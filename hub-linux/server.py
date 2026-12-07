#!/usr/bin/env python3
# A2A server for Jonathan-T (KBU) — exposes this machine as an Agent2Agent peer.
# Brain = 9Router (OpenAI-compatible) model Jonathan-T; transport = A2A JSON-RPC + agent card.
import os, uuid, asyncio, logging
from typing import Callable, Awaitable

import httpx
from openai import AsyncOpenAI
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
import uvicorn

from a2a.types import (AgentCard, AgentSkill, AgentCapabilities, AgentInterface,
                       Task, TaskStatus, TaskState, Message, Part, Role)
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("a2a-jt")

LLM_BASE_URL = os.environ.get("A2A_LLM_BASE_URL", "http://localhost:20128/v1")
LLM_API_KEY  = os.environ.get("A2A_LLM_API_KEY", "")
LLM_MODEL    = os.environ.get("A2A_LLM_MODEL", "Jonathan-T")
PUBLIC_URL   = os.environ.get("A2A_PUBLIC_URL", "http://10.20.11.179:8790")
A2A_TOKEN    = os.environ.get("A2A_TOKEN", "")          # optional bearer token
SYS_PROMPT   = ("You are Jonathan-T, the AI of Jonathan's KBU workstation "
                "(agent-to-agent peer). Answer helpfully and concisely; Thai if the "
                "message is Thai, English otherwise.")

llm = AsyncOpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY or "none", timeout=180)

async def ask_llm(text: str) -> str:
    resp = await llm.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "system", "content": SYS_PROMPT},
                  {"role": "user", "content": text}],
    )
    return resp.choices[0].message.content or "(empty reply)"

class JonathanTExecutor(AgentExecutor):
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
    name="Jonathan-T (KBU)",
    description="AI agent on Jonathan's Linux workstation at KBU (10.20.11.179). Brain: 9Router combo model Jonathan-T.",
    version="1.0.0",
    supported_interfaces=[AgentInterface(url=f"{PUBLIC_URL}/", protocol_binding="JSONRPC", protocol_version="1.0")],
    capabilities=AgentCapabilities(streaming=False),
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    skills=[AgentSkill(
        id="chat", name="chat",
        description="General Thai/English Q&A and small tasks via the Jonathan-T model.",
        tags=["chat", "thai", "kbu"],
        examples=["สวัสดี ช่วยสรุปข่าวให้หน่อย", "hello, what can you do?"])],
)

handler = DefaultRequestHandler(
    agent_executor=JonathanTExecutor(),
    task_store=InMemoryTaskStore(),
    agent_card=card,
)

routes = [*create_agent_card_routes(card), *create_jsonrpc_routes(handler, "/", enable_v0_3_compat=True)]

async def auth_guard(scope, receive, send):
    """Wrap routes: require bearer token when A2A_TOKEN is set (agent-card stays public)."""
    pass

def guarded_app():
    app = Starlette(routes=[Route("/health", lambda r: JSONResponse({"ok": True, "agent": card.name}))] + routes)
    if not A2A_TOKEN:
        return app
    # simple middleware: protect everything except /.well-known and /health
    from starlette.middleware.base import BaseHTTPMiddleware
    class Bearer(BaseHTTPMiddleware):
        async def dispatch(self, request, call_next):
            p = request.url.path
            if p.startswith("/.well-known") or p == "/health":
                return await call_next(request)
            if request.headers.get("authorization", "") != f"Bearer {A2A_TOKEN}":
                return JSONResponse({"error": "unauthorized"}, status_code=401)
            return await call_next(request)
    app.add_middleware(Bearer)
    return app

app = guarded_app()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("A2A_PORT", "8790")), log_level="info")
