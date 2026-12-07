# สถาปัตยกรรม A2A ของโจนาธาน

## 1. ภาพรวม

A2A (Agent2Agent) v1.0 = JSON-RPC 2.0 + agent card ที่ `/.well-known/agent-card.json`
ทุก peer พูดภาษาเดียวกัน จึงเรียกกันได้โดยไม่ต้องรู้ว่าเบื้องหลังเป็นเครื่องอะไร

```
client (any peer)            hub 10.20.11.179:8790                9Router :20128
       │                              │                                  │
       │  POST /  SendMessage         │                                  │
       │  A2A-Version: 1.0            │  chat.completions (model=Jonathan-T)
       │  Authorization: Bearer T     ├─────────────────────────────────►│
       │◄──── result.task.artifacts ──┤◄───────────── text ─────────────┤
```

- **hub** ไม่ได้แปลข้อความเป็นอย่างอื่น — มันแค่ยิง prompt ที่ได้เข้า LLM ของ 9Router
  แล้วห่อคำตอบกลับเป็น A2A `Task` ที่ `COMPLETED` (หรือ `FAILED`)
- เพราะ 9Router อยู่บน LAN เครื่อง peer (Windows/Mac) **ไม่ต้องมี API key** ของตัวเอง
  ต้องมีแค่ bearer token ของ A2A

## 2. Registry (:8791) — ทำไมต้องมี

ปัญหา: peer อยู่หลัง DHCP IP เปลี่ยนทุกครั้งที่รีบูต
ทางแก้: peer **รายงานตัวเอง** (self-register) ทุกครั้งที่ start

```
peer start ── POST /register {name,hostname,ip,port,agent} ──► registry
                                                              │ merge
                                                              ▼
                                                        ~/a2a/peers.json
hub อยากคุยกับ peer ── อ่าน peers.json ──► http://<ip>:<port>/ SendMessage
```

registry เป็น LAN-only, ไม่เก็บ secret, endpoint: `POST /register`, `GET /peers`,
`GET /kit/a2a-windows-kit.zip` (ดาวน์โหลดชุดติดตั้ง)

## 3. ส่วนประกอบในโค้ด

### hub-linux/
| ไฟล์ | หน้าที่ |
|---|---|
| `server.py` | A2A server :8790 ของ Jonathan-T (agent card, executor, เรียก 9Router) |
| `registry.py` | registry :8791 (peers + แจก kit zip) |
| `call_peer.py` | caller: hub → peer ปลายทาง (อ่าน `peers.json` + `peer_tokens.json`) — **ห้ามตั้งชื่อ `a2a.py`** เพราะจะบังแพ็กเกจ `a2a` |
| `client.py` | caller แบบระบุ URL/token ตรง ๆ (ใช้ทดสอบ) |
| `make-kit-env.py` | สร้าง `windows-kit/a2a.env` จากค่าจริงตอนรัน (กัน secret รั่วผ่าน agent) |
| `set_a2a_env.py`, `fix_a2a_env.py` | ตั้ง/ซ่อม `a2a.env` ของ hub |
| `enable_hermes_a2a.py` | ผูก A2A เข้ากับ Hermes ให้ agent เรียกได้ |
| `systemd/` | unit `a2a-jonathan.service`, `a2a-registry.service` |

### peer kit (windows-kit/ , mac/)
| ไฟล์ | หน้าที่ |
|---|---|
| `server.py` | A2A server :8790 ของเครื่องนั้น + self-register เข้า registry ตอน start |
| `talk.py` | ยิงข้อความจากเครื่องนั้นไปหา hub |
| `run.bat` / `run.sh` | สร้าง venv, ติดตั้งแพ็กเกจ, เปิด firewall, start |
| `a2a.env.example` | โครง config (ค่าจริงอยู่ใน `a2a.env` ที่ไม่ commit) |

## 4. สัญญาการเรียก (หัวข้อที่พลาดบ่อย)

1. ต้องมี header `A2A-Version: 1.0` — ไม่มี = 400/406
2. ต้องมี `Authorization: Bearer <token>` — ผิด/ไม่มี = 401
3. body เป็น JSON-RPC: `{"jsonrpc":"2.0","id":"1","method":"SendMessage","params":{"message":{...}}}`
4. `message.messageId` ต้องเป็น uuid ใหม่ทุกครั้ง
5. คำตอบอยู่ที่ `result.task.artifacts[*].parts[*].text`
6. timeout ควร ≥ 180s (LLM ตอบช้าได้)

## 5. พอร์ต

| พอร์ต | บริการ | เครื่อง |
|---|---|---|
| 8790 | A2A server (Jonathan-T) | hub + ทุก peer |
| 8791 | A2A registry + kit download | hub |
| 20128 | 9Router (OpenAI-compatible) | hub |

> หลีกเลี่ยง 8792 (ถูกใช้โดยบูธ kiosk) เมื่อทดสอบชั่วคราว ให้ใช้ 8797

## 6. Ops

```bash
sudo systemctl restart a2a-jonathan a2a-registry
journalctl -u a2a-jonathan -f
curl -s http://10.20.11.179:8790/.well-known/agent-card.json | jq .
curl -s http://10.20.11.179:8791/peers | jq .
```

## 7. ประวัติย่อ

- 2026-08-20 เริ่มเชื่อม Linux ↔ Windows (3-agent family: โจนาธาน / โค้กแข็งปวย / ทองคุง)
- 2026-12-02 เพิ่ม registry :8791 + windows-kit ที่ self-register, smoke test ครบวงจร
- 2026-12-07 ย้าย backup มารวมที่ repo `jonathanA2A-MAC` (โค้ด + docs, ไม่มี secret)
