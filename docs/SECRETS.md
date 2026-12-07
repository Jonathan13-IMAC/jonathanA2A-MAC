# ความลับ — ห้าม commit

Repo นี้อาจเป็น public ได้ ก็ต่อเมื่อไม่มีไฟล์เหล่านี้:

| ไฟล์ | มีอะไร |
|---|---|
| `a2a.env` (hub, และใน kit) | `A2A_LLM_API_KEY` (sk-…), `A2A_TOKEN`, `A2A_LLM_MODEL`, `A2A_PUBLIC_URL` |
| `.a2a_token` / `.a2a_out_token` | bearer token ขาเข้า/ขาออกของ hub |
| `.jt_key` | คีย์ที่สคริปต์ env ใช้ |
| `peer_tokens.json` | token ของ peer ปลายทาง (เช่น `windows`) |
| `peers.json` | IP/hostname ของ peer (ไม่ใช่ความลับ แต่เปลี่ยนเองทุกครั้งที่รีบูต) |
| `venv/`, `windows-kit.zip` | ของที่สร้างใหม่ได้ — ไม่ต้อง commit |

## ไฟล์ที่ commit แทน

- `*.env.example` — โครงไฟล์ ไม่มีค่า secret
- `peers.json` ไม่ commit (สร้างใหม่เมื่อ peer รายงานตัว)

## วิธีคืนค่า (กู้จาก backup นี้)

```bash
cd ~/a2a
cp hub-linux/a2a.env.example a2a.env && chmod 600 a2a.env
# เติมค่าจริง: API key จาก 9Router, token สุ่มใหม่ (openssl rand -hex 16)
python3 make-kit-env.py          # สร้าง windows-kit/a2a.env จากค่าจริงแบบ runtime (ไม่ผ่าน string ของ agent)
```

## กติกาสำคัญ

- **ห้ามเขียนไฟล์ secret ด้วย write_file / string interpolation ของ agent** — ตัวกรอง secret
  จะแทนค่าเป็น `REDACTED` กลางไฟล์ ให้ใช้สคริปต์ที่อ่าน-คัดลอก bytes จริงตอนรัน (`make-kit-env.py`)
- ส่ง token ให้เครื่องอื่นแบบ out-of-band (พิมพ์เอง / คัดลอกในเครื่อง) ไม่ผ่านแชท
