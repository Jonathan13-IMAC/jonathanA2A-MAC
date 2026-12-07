# A2A บน Mac (jonathanA2A-MAC)

บทบาท: เป็น peer ของเครือข่าย A2A — สมองคือ 9Router บน hub Linux (`10.20.11.179:20128`)
เครื่อง Mac ไม่ต้องมี API key ของตัวเอง

## ติดตั้ง

```bash
cd ~/jonathanA2A-MAC/mac
cp a2a.env.example a2a.env
nano a2a.env          # ใส่ A2A_TOKEN / A2A_PEER_TOKEN ที่ hub ให้มา
./run.sh
```

ครั้งแรกจะสร้าง `venv` + ติดตั้งแพ็กเกจ แล้วสตาร์ท server ที่พอร์ต 8790
และ **รายงานตัวเอง** เข้า registry ของ hub (`:8791`) อัตโนมัติ

ตรวจว่าลงทะเบียนแล้ว (รันบน hub หรือเครื่องไหนก็ได้ใน LAN):

```bash
curl -s http://10.20.11.179:8791/peers | python3 -m json.tool
```

## ทดสอบขา Mac → hub

```bash
./venv/bin/python talk.py "สวัสดี ผมส่งจาก Mac"
```

## ทดสอบขา hub → Mac

บน hub:
```bash
cd ~/a2a && ./venv/bin/python a2a.py --peer mac "ทดสอบเรียกกลับมาที่แมค"
```

## หมายเหตุ macOS

- ครั้งแรก macOS จะเด้งถาม *"Do you want the application python to accept incoming network connections?"* → **Allow**
  (ถ้าเผลอกด Deny: System Settings → Network → Firewall → Options → เอา python ออก/เพิ่มใหม่)
- เปิดค้างไว้ = ทำงานอยู่ ปิด Ctrl+C = หยุด
- ให้เปิดทุกครั้งหลังรีบูต หรือทำ LaunchAgent (ดู `com.jonathan.a2a.plist.example`)

## ไฟล์

| ไฟล์ | หน้าที่ |
|---|---|
| `server.py` | A2A server :8790 + self-register (ชื่อ peer มาจาก `A2A_PEER_NAME`, ค่าเริ่มต้น `mac`) |
| `talk.py` | client ยิงข้อความไปหา hub |
| `run.sh` | ติดตั้ง + สตาร์ท |
| `a2a.env.example` | โครง config (ไฟล์จริง `a2a.env` ไม่ commit) |
