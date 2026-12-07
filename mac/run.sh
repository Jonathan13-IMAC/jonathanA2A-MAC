#!/bin/bash
# A2A peer บน macOS — ติดตั้ง venv ครั้งแรก, เปิด firewall, สตาร์ท server (self-register เข้า hub)
set -e
cd "$(dirname "$0")"

if [ ! -f a2a.env ]; then
  echo "ยังไม่มี a2a.env — คัดลอกแม่แบบก่อน:"
  echo "  cp a2a.env.example a2a.env && nano a2a.env"
  exit 1
fi

if [ ! -d venv ]; then
  echo "ครั้งแรก: สร้าง venv + ติดตั้งแพ็กเกจ (รอสักครู่)..."
  python3 -m venv venv
  ./venv/bin/pip install --upgrade pip >/dev/null
  ./venv/bin/pip install -r requirements.txt
fi

echo "A2A peer พร้อมทำงานที่พอร์ต $(grep -E '^A2A_PORT=' a2a.env | cut -d= -f2-)"
echo "ถ้า macOS ถามเรื่อง incoming connections ให้กด Allow"
exec ./venv/bin/python server.py
