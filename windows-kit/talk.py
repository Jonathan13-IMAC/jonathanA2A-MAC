#!/usr/bin/env python3
# Talk from Windows to the Linux A2A peer (Jonathan-T). Usage: py talk.py "your message"
import os, sys, json, uuid, asyncio
from pathlib import Path
import httpx

HERE = Path(__file__).resolve().parent
for line in (HERE / "a2a.env").read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip())

BASE = os.environ.get("A2A_PEER_URL", "http://10.20.11.179:8790")
TOKEN = os.environ.get("A2A_PEER_TOKEN", "")

async def main():
    text = " ".join(sys.argv[1:]) or "สวัสดี Jonathan-T"
    hdrs = {"A2A-Version": "1.0", "Content-Type": "application/json"}
    if TOKEN:
        hdrs["Authorization"] = f"Bearer {TOKEN}"
    rpc = {"jsonrpc": "2.0", "id": "1", "method": "SendMessage", "params": {
        "message": {"messageId": str(uuid.uuid4()), "role": "ROLE_USER", "parts": [{"text": text}]}}}
    async with httpx.AsyncClient(timeout=180) as c:
        r = await c.post(BASE + "/", json=rpc, headers=hdrs)
        res = r.json()
        if "error" in res:
            print("ERROR:", json.dumps(res["error"], ensure_ascii=False)); return
        task = res.get("result", {})
        task = task.get("task", task)
        for art in task.get("artifacts", []):
            for p in art.get("parts", []):
                print("JONATHAN-T:", p.get("text", p))
        print("STATE:", task.get("status", {}).get("state"))

asyncio.run(main())
