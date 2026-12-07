#!/usr/bin/env python3
# Tiny hub helper on :8791 — serves the Windows A2A kit zip and stores peer registrations.
# Peers POST {"name","hostname","ip","port","agent"} -> merged into ~/a2a/peers.json
# so the Linux box knows how to call them back. LAN-only tool, no secrets stored here.
import json, os, time, tempfile
from pathlib import Path
from starlette.applications import Starlette
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

BASE = Path(os.environ.get("A2A_HOME", Path.home() / "a2a"))
KIT = BASE / "windows-kit.zip"
PEERS = BASE / "peers.json"

def read_peers():
    try:
        return json.loads(PEERS.read_text())
    except Exception:
        return {}

def write_peers(d):
    fd, tmp = tempfile.mkstemp(dir=str(BASE))
    with os.fdopen(fd, "w") as f:
        json.dump(d, f, indent=2, ensure_ascii=False)
    os.replace(tmp, PEERS)

async def home(r):
    return JSONResponse({
        "service": "a2a-registry",
        "kit": "/kit/a2a-windows-kit.zip" if KIT.exists() else None,
        "endpoints": ["POST /register", "GET /peers", "GET /kit/a2a-windows-kit.zip"],
    })

async def kit(r):
    if not KIT.exists():
        return JSONResponse({"error": "kit zip missing; rebuild it"}, status_code=404)
    return FileResponse(KIT, media_type="application/zip", filename="a2a-windows-kit.zip")

async def register(r):
    try:
        body = await r.json()
    except Exception:
        return JSONResponse({"error": "need JSON body"}, status_code=400)
    name = str(body.get("name", "peer")).strip() or "peer"
    if "ip" not in body or "port" not in body:
        return JSONResponse({"error": "ip and port required"}, status_code=400)
    entry = {k: body[k] for k in ("hostname", "ip", "port", "agent") if k in body}
    entry["last_seen"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    peers = read_peers()
    old = peers.get(name, {})
    entry["first_seen"] = old.get("first_seen", old.get("last_seen", entry["last_seen"]))
    peers[name] = entry
    write_peers(peers)
    return JSONResponse({"ok": True, "name": name, **entry})

async def peers(r):
    return JSONResponse(read_peers())

app = Starlette(routes=[
    Route("/", home),
    Route("/kit/a2a-windows-kit.zip", kit),
    Route("/register", register, methods=["POST"]),
    Route("/peers", peers),
])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("REGISTRY_PORT", "8791")), log_level="info")
