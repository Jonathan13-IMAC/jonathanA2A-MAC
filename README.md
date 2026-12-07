# Jonathan A2A Network — Backup (MAC / multi-machine)

Backup repo ของเครือข่าย Agent2Agent (A2A protocol v1.0, JSON-RPC) ที่พี่ทองใช้เชื่อม
เครื่องต่าง ๆ เข้าหากัน — เก็บ **โค้ด + config + เอกสาร** ทั้งหมดไว้ที่นี่

> ⚠️ Repo นี้ **ไม่เก็บความลับ** (token / API key) — ดู `docs/SECRETS.md`

---

## โครงข่าย

```
                 ┌───────────────────────────────────────────┐
                 │  Linux hub  10.20.11.179  (กล่อง PVE/Ubuntu)│
                 │  ├─ :8790  a2a-jonathan   ← สมอง Jonathan-T │
                 │  │          9Router :20128 (OpenAI-compat)   │
                 │  └─ :8791  a2a-registry   ← รับรายงานตัว peer│
                 └───────┬───────────────────────┬─────────────┘
                         │ LAN                   │ LAN
          ┌──────────────▼─────────┐   ┌─────────▼──────────────┐
          │ Windows "โค้กแข็งปวย"   │   │ Mac (jonathanA2A-MAC)   │
          │ :8790 peer server       │   │ :8790 peer server       │
          │ self-register → :8791   │   │ self-register → :8791   │
          └─────────────────────────┘   └─────────────────────────┘
```

- ทุกเครื่องเป็น A2A peer: เปิด `/.well-known/agent-card.json` + รับ `SendMessage`
- เครื่อง peer ไม่ต้องมี API key ของตัวเอง — สมองคือ 9Router บน hub (LAN)
- Peer รายงานตัว (IP:port) เข้า registry อัตโนมัติเมื่อ start → hub เรียกกลับได้โดยไม่ต้องพิมพ์ IP

## โฟลเดอร์

| path | คืออะไร |
|---|---|
| `hub-linux/` | โค้ดฝั่ง hub: `server.py` (:8790), `registry.py` (:8791), `call_peer.py` (caller ไปหา peer), `client.py`, สคริปต์ env, systemd unit |
| `windows-kit/` | ชุดสำหรับเครื่อง Windows (โค้กแข็งปวย): `server.py`, `talk.py`, `run.bat` |
| `mac/` | ชุดสำหรับ Mac: `server.py`, `talk.py`, `run.sh` |
| `docs/` | สถาปัตยกรรม, วิธีติดตั้ง, นโยบายความลับ |
| `scripts/backup-a2a.sh` | สคริปต์ดึงของสดจากเครื่อง hub → commit → push repo นี้ |

## เริ่มเร็ว

```bash
# hub (Linux)
bash hub-linux/install-hub.sh          # ตาม docs/QUICKSTART.md

# Mac
cd mac && ./run.sh

# Windows
windows-kit\run.bat   (คลิกขวา → Run as administrator ครั้งแรก)
```

## API ย่อ

```
GET  http://HUB:8790/.well-known/agent-card.json      # public
POST http://HUB:8790/                                 # SendMessage (ต้อง Bearer token + A2A-Version: 1.0)
POST http://HUB:8791/register  {"name","hostname","ip","port","agent"}
GET  http://HUB:8791/peers
GET  http://HUB:8791/kit/a2a-windows-kit.zip
```

ดูรายละเอียดที่ `docs/ARCHITECTURE.md`

---
Backup นี้ทำจากเครื่อง hub `10.20.11.179` — ต้นฉบับสดอยู่ที่ `~/a2a/`
