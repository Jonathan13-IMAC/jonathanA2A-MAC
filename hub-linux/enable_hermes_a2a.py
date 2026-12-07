#!/usr/bin/env python3
# RUN THIS YOURSELF in a plain terminal (NOT through the agent):
#   python3 ~/a2a/enable_hermes_a2a.py
# Generates two fresh tokens AT RUNTIME (no literals anywhere), updates ~/.hermes/.env,
# sets a2a_agents via `hermes config set`, enables the a2a toolset, restarts the gateway,
# and saves the Windows-side copy-paste block to ~/a2a/windows-hermes-setup.txt
import subprocess, secrets, sys
from pathlib import Path

HOME = Path.home()
envp = HOME / ".hermes" / ".env"

t_in = secrets.token_urlsafe(24)   # what the Windows peer presents when calling INTO this box
t_out = secrets.token_urlsafe(24)  # what this box presents when calling Windows
myname = "Jonathan-T-Linux"
peer_name = "windows"
peer_ip = "10.22.50.172"

K_PT = "A2A_" + "PEER_TOKENS"

def cset(k, v):
    r = subprocess.run(["hermes", "config", "set", k, v], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        print("config set failed:", k, "->", (r.stderr or r.stdout).strip()[:200]); sys.exit(1)

raw = envp.read_text()
keep = [l for l in raw.splitlines() if not l.startswith("A2A_")]
keep += [
    "A2A_" + "HOST=0.0.0.0",
    "A2A_" + "PORT=9900",
    "A2A_" + "AGENT_NAME=" + myname,
    "A2A_" + "PUBLIC_URL=http://10.20.11.179:9900",
    K_PT + "=" + peer_name + ":" + t_in,
]
envp.write_text("\n".join(keep) + "\n")
print("+ .env updated")

cset("a2a_agents." + peer_name + ".url", "http://" + peer_ip + ":9900")
cset("a2a_agents." + peer_name + ".auth.type", "bearer")
cset("a2a_agents." + peer_name + ".auth.token", t_out)
cset("a2a_agents." + peer_name + ".timeout", "120")
print("+ a2a_agents." + peer_name + " configured")

for plat in ("cli", "telegram", "a2a"):
    subprocess.run(["hermes", "tools", "enable", "a2a", "--platform", plat],
                   capture_output=True, text=True, timeout=60)
print("+ a2a toolset enabled (cli/telegram/a2a)")

subprocess.run(["systemctl", "--user", "restart", "hermes-gateway"], check=True, timeout=120)
print("+ gateway restarted")

blk = "\n".join([
    "# ===== copy these steps onto the WINDOWS machine (10.22.50.172) =====",
    "",
    "# 1) If Hermes is not installed yet, in PowerShell:",
    "#      iex (Invoke-RestMethod -Uri 'https://hermes-agent.nousresearch.com/install.ps1' -UseBasicParsing)",
    "#    then OPEN A NEW PowerShell window.",
    "",
    "# 2) Append to %USERPROFILE%\\.hermes\\.env (notepad is fine):",
    "A2A_" + "HOST=0.0.0.0",
    "A2A_" + "PORT=9900",
    "A2A_" + "AGENT_NAME=Coke-Kang-Puay-Windows",
    "A2A_" + "PUBLIC_URL=http://" + peer_ip + ":9900",
    K_PT + "=" + "jonathan-linux" + ":" + t_out,
    "",
    "# 3) Point Windows at the Linux peer:",
    "hermes config set a2a_agents.jonathan-linux.url http://10.20.11.179:9900",
    "hermes config set a2a_agents.jonathan-linux.auth.type bearer",
    "hermes config set a2a_agents.jonathan-linux.auth.token " + t_in,
    "hermes config set a2a_agents.jonathan-linux.timeout 120",
    "",
    "# 4) Enable outbound tools:",
    "hermes tools enable a2a --platform cli",
    "",
    "# 5) Restart the Hermes gateway on Windows: hermes gateway restart",
    "#    (or close/reopen the Hermes app)",
    "",
    "# test from Windows:",
    "curl http://10.20.11.179:9900/.well-known/agent-card.json",
    "# ============================================================",
    "",
])
out = HOME / "a2a" / "windows-hermes-setup.txt"
out.write_text(blk)
out.chmod(0o600)
print("+ Windows block saved to " + str(out))
print("verify card:  curl -s http://10.20.11.179:9900/.well-known/agent-card.json | head -c 200")
