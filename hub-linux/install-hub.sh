#!/bin/bash
# ติดตั้ง A2A hub บน Linux — รันจาก hub-linux/ หลังคัดลอกไฟล์มาไว้ใน ~/a2a
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f a2a.env ]; then
  cp a2a.env.example a2a.env
  chmod 600 a2a.env
  echo "สร้าง a2a.env จากแม่แบบแล้ว — เติม A2A_LLM_API_KEY และ A2A_TOKEN ก่อนรันซ้ำ"
  exit 1
fi

python3 -m venv venv
./venv/bin/pip install --upgrade pip >/dev/null
./venv/bin/pip install -r requirements.txt

TOK=$(grep -E '^A2A_TOKEN=' a2a.env | cut -d= -f2-)
printf '%s' "$TOK" > .a2a_token && chmod 600 .a2a_token

sudo cp systemd/*.service /etc/systemd/system/ 2>/dev/null || cp systemd/*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now a2a-jonathan a2a-registry

sleep 2
echo "--- agent card ---"
curl -s localhost:8790/.well-known/agent-card.json | head -c 200; echo
echo "--- registry ---"
curl -s localhost:8791/ | head -c 200; echo
echo "เสร็จ — ทดสอบ: ./venv/bin/python client.py http://127.0.0.1:8790 \"สวัสดี\""
