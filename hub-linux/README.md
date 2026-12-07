# A2A Agent — Jonathan-T @ 10.20.11.179:8790

Server A2A (Agent2Agent protocol v1.0, JSON-RPC) on this Linux box.
Brain: 9Router model `Jonathan-T`. Managed by systemd unit `a2a-jonathan`.

## Discover
GET http://10.20.11.179:8790/.well-known/agent-card.json   (public)

## Call (from any machine on the LAN)
Headers required:
- `A2A-Version: 1.0`
- `Authorization: Bearer <token>`  — token in `~/.a2a_token` (mode 600)

Method: `SendMessage`
```json
{"jsonrpc":"2.0","id":"1","method":"SendMessage","params":{
  "message":{"messageId":"<uuid>","role":"ROLE_USER","parts":[{"text":"สวัสดี"}]}}}
```
Reply is in `result.task.artifacts[*].parts[*].text`.

## Quick test (local)
    cd ~/a2a && A2A_TOKEN=$(cat .a2a_token) ./venv/bin/python client.py http://10.20.11.179:8790 "ข้อความ"

## From another agent (e.g. โค้กแข็งปวย Windows)
pip install "a2a-sdk" then ClientFactory().create_from_url("http://10.20.11.179:8790/.well-known/agent-card.json")
— or just raw JSON-RPC above. Hand over the bearer token out-of-band.

## Ops
sudo systemctl restart a2a-jonathan ; journalctl -u a2a-jonathan -f
Env: ~/a2a/a2a.env (API key, token, model, public URL). Port: 8790.

## Two-way with Windows peer (Coke Kang Puay)
- Windows kit zip: ~/a2a/windows-kit.zip served on http://10.20.11.179:8791/kit/a2a-windows-kit.zip
  (systemd unit a2a-registry, code ~/a2a/registry.py: POST /register, GET /peers)
- Kit self-registers its IP:port to :8791 on start; hub stores ~/a2a/peers.json (no secrets).
- Windows A2A inbound token: ~/a2a/peer_tokens.json (same value in kit a2a.env, A2A_TOKEN).
- Call Windows peer from here: cd ~/a2a && ./venv/bin/python call_peer.py "message"   (reads peers.json+peer_tokens.json)
- Windows -> Linux: kit's talk.py (A2A_PEER_URL/TOKEN baked into kit a2a.env) or raw JSON-RPC above.
- Rebuild kit env safely: python3 ~/a2a/make-kit-env.py (copies key bytes at runtime; NEVER build env files
  with write_file/execute_code string interpolation — the secret-redaction filter replaces keys with
  redacted placeholders inside written files).
- Smoke test pattern: run kit server locally on a free port (8797 ok; 8792 taken by booths),
  verify register/card/401/COMPLETED, then kill, reset peers.json to {}, re-zip.

## ⚠️ กติกาชื่อไฟล์ (สำคัญ)
ห้ามมีไฟล์ชื่อ `a2a.py` ในโฟลเดอร์นี้ — มันจะบังแพ็กเกจ `a2a` (a2a-sdk) ที่ `server.py` import
ผลคือ service ตายทันทีแบบ crash-loop: `ImportError`/ขึ้นข้อความ peer ไม่ลงทะเบียน แล้วพอร์ต 8790 ไม่เปิด
(เคยเกิดขึ้น 2026-12-07 — แก้โดยเปลี่ยนชื่อเป็น `call_peer.py`) ถ้าเพิ่มสคริปต์ใหม่ ให้ใช้ชื่ออื่นเสมอ
