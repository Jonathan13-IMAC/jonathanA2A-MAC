#!/usr/bin/env python3
# Linux -> peer (e.g. Windows) A2A caller. Reads peers.json written by the registry.
# Usage: python call_peer.py [--peer windows] [--url http://IP:PORT] [--token T] "message"
import json, os, sys, uuid, asyncio
from pathlib import Path
import httpx

BASE_DIR = Path(__file__).resolve().parent
PEERS = BASE_DIR / "peers.json"

def pop_flag(args, name):
    if name in args:
        i = args.index(name)
        val = args[i + 1]
        del args[i:i + 2]
        return val
    return None

async def main():
    args = sys.argv[1:]
    peer = pop_flag(args, "--peer") or "windows"
    url = pop_flag(args, "--url")
    token = pop_flag(args, "--token")
    text = " ".join(args) or "สวัสดี ผมคือ Jonathan-T จากกล่อง Linux"
    if not url or not token:
        try:
            info = json.loads(PEERS.read_text()).get(peer, {})
        except Exception:
            info = {}
        if not token:
            try:
                token = json.loads((BASE_DIR / "peer_tokens.json").read_text()).get(peer, "")
            except Exception:
                token = ""
        if not info and not url:
            sys.exit(f"peer '{peer}' not registered yet (waiting for it to call the registry on :8791)")
        url = url or f"http://{info['ip']}:{info.get('port', 8790)}"
        token = token or info.get("token", "")
    hdrs = {"A2A-Version": "1.0", "Content-Type": "application/json"}
    if token:
        hdrs["Authorization"] = f"Bearer {token}"
    rpc = {"jsonrpc": "2.0", "id": "1", "method": "SendMessage", "params": {
        "message": {"messageId": str(uuid.uuid4()), "role": "ROLE_USER", "parts": [{"text": text}]}}}
    async with httpx.AsyncClient(timeout=180) as c:
        try:
            card = (await c.get(f"{url}/.well-known/agent-card.json", headers=hdrs)).json()
            print("AGENT:", card.get("name"), "|", card.get("description"))
        except Exception as e:
            print("card fetch failed:", e)
        r = await c.post(url.rstrip("/") + "/", json=rpc, headers=hdrs)
        res = r.json()
        if "error" in res:
            sys.exit("ERROR: " + json.dumps(res["error"], ensure_ascii=False))
        task = res.get("result", {})
        task = task.get("task", task)
        for art in task.get("artifacts", []):
            for p in art.get("parts", []):
                print("REPLY:", p.get("text", p))
        print("STATE:", task.get("status", {}).get("state"))

if __name__ == "__main__":
    asyncio.run(main())
