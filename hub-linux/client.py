#!/usr/bin/env python3
# Minimal A2A client: discover an agent card, send a message, print the reply.
# Usage: python client.py [agent_base_url] "message"
import asyncio, json, sys, os, uuid, httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://10.20.11.179:8790"
TEXT = sys.argv[2] if len(sys.argv) > 2 else "สวัสดี แนะนำตัวหน่อย"
TOKEN = os.environ.get("A2A_TOKEN", "")
HDRS = {"A2A-Version": "1.0", "Accept": "application/json"}
if TOKEN:
    HDRS["Authorization"] = f"Bearer {TOKEN}"

async def main():
    async with httpx.AsyncClient(timeout=180) as c:
        card = (await c.get(f"{BASE}/.well-known/agent-card.json", headers=HDRS)).json()
        print("AGENT:", card.get("name"), "|", card.get("description"))
        rpc = {"jsonrpc": "2.0", "id": "1", "method": "SendMessage", "params": {
            "message": {"messageId": str(uuid.uuid4()), "role": "ROLE_USER",
                        "parts": [{"text": TEXT}]}}}
        r = await c.post(BASE + "/", json=rpc, headers={**HDRS, "Content-Type": "application/json"})
        print("HTTP", r.status_code)
        res = r.json()
        if "error" in res:
            print(json.dumps(res["error"], ensure_ascii=False, indent=2)); return
        task = res.get("result", {})
        task = task.get("task", task)  # spec-1.0 wraps in {"task": ...}
        for art in task.get("artifacts", []):
            for p in art.get("parts", []):
                print("REPLY:", p.get("text", p))
        st = task.get("status", {})
        print("STATE:", st.get("state"))

asyncio.run(main())
