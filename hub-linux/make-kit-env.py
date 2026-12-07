#!/usr/bin/env python3
"""Build windows-kit/a2a.env by copying the live key bytes at runtime.
Nothing secret ever passes through an agent-visible string or tool output."""
from pathlib import Path

src = Path.home() / "a2a" / "a2a.env"
dst = Path.home() / "a2a" / "windows-kit" / "a2a.env"
kv = {}
for ln in src.read_text().splitlines():
    if "=" in ln and not ln.strip().startswith("#"):
        k, _, v = ln.partition("=")
        kv[k.strip()] = v.strip()

key_line = "A2A_LLM_API_KEY=" + kv["A2A_LLM_API_KEY"]
assert "*" not in key_line and "reda" not in key_line.lower(), "source key looks redacted"
assert key_line.split("=", 1)[1].startswith("sk-"), "unexpected key shape"

out = f"""# A2A Windows kit — keep private
A2A_LLM_BASE_URL=http://10.20.11.179:20128/v1
{key_line}
A2A_LLM_MODEL=Jonathan-T
A2A_PORT=8790
A2A_TOKEN=CHANGE_ME_SHARED_SECRET
A2A_REGISTRY=http://10.20.11.179:8791/register
A2A_PEER_URL=http://10.20.11.179:8790
A2A_PEER_TOKEN={kv['A2A_TOKEN']}
"""
dst.write_text(out)
back = dst.read_text()
print("bytes match source key line:", key_line in back)
print("no redaction markers:", "redacted" not in back and "\xab" not in back)
print("line count:", len(back.splitlines()))
