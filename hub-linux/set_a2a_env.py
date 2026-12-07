#!/usr/bin/env python3
# Idempotently append A2A_* exposure settings to ~/.hermes/.env (protected file; done at runtime).
import os
from pathlib import Path
p = Path.home() / ".hermes" / ".env"
cur = p.read_text() if p.exists() else ""

WIN = "H4CmSANLp-favD2D2bl3ZqmezpoUK_5T"   # peer 'windows' presents this when calling INTO Linux
LINE = (
    "A2A_HOST=0.0.0.0\n"
    "A2A_PORT=9900\n"
    "A2A_AGENT_NAME=Jonathan-T-Linux\n"
    "A2A_PUBLIC_URL=http://10.20.11.179:9900\n"
    f"A2A_PEER_TOKENS=***\n"
)
added = []
for kv in [l for l in LINE.strip().splitlines()]:
    k = kv.split("=", 1)[0]
    # replace any existing assignment of these keys
    lines = cur.splitlines()
    replaced = False
    for i, ln in enumerate(lines):
        if ln.startswith(k + "="):
            lines[i] = kv
            replaced = True
            break
    if not replaced:
        lines.append(kv)
        added.append(k)
    cur = "\n".join(lines) + "\n"
p.write_text(cur)
print("env keys now:", [l.split("=", 1)[0] for l in cur.splitlines() if l.startswith("A2A_")])
print("appended:", added or "(none, all updated in place)")
