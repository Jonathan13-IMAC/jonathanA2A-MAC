# QUICKSTART — ติดตั้ง hub ใหม่ / เครื่องใหม่

## A. hub Linux (10.20.11.179)

```bash
git clone https://github.com/Jonathan13-IMAC/jonathanA2A-MAC.git ~/a2a-src
mkdir -p ~/a2a && cp -r ~/a2a-src/hub-linux/* ~/a2a/
cd ~/a2a

# 1) venv
python3 -m venv venv && ./venv/bin/pip install -r requirements.txt

# 2) config (ห้าม commit)
cp a2a.env.example a2a.env && chmod 600 a2a.env
nano a2a.env          # เติม A2A_LLM_API_KEY, A2A_TOKEN (openssl rand -hex 16)

# 3) token ฝั่ง caller
echo -n "$(grep '^A2A_TOKEN=' a2a.env | cut -d= -f2-)" > .a2a_token && chmod 600 .a2a_token

# 4) systemd
sudo cp systemd/*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now a2a-jonathan a2a-registry

# 5) ทดสอบ
curl -s localhost:8790/.well-known/agent-card.json | head -c 300
./venv/bin/python client.py http://127.0.0.1:8790 "สวัสดี"
```

ถ้าจะแจก kit ให้เครื่องอื่น: `python3 make-kit-env.py` แล้ว `zip -r windows-kit.zip windows-kit`

## B. Mac

```bash
git clone https://github.com/Jonathan13-IMAC/jonathanA2A-MAC.git ~/a2a-mac
cd ~/a2a-mac/mac
cp a2a.env.example a2a.env && nano a2a.env   # ใส่ token ที่ hub ให้มา
./run.sh
```

Mac จะรายงานตัวเข้า registry `:8791` เอง — ตรวจได้ที่ `curl http://10.20.11.179:8791/peers`

> macOS อาจถาม permission "accept incoming connections" ครั้งแรก → Allow
> (System Settings → Network → Firewall)

## C. Windows (โค้กแข็งปวย)

1. ติดตั้ง Python 3.11/3.12 (ติ๊ก *Add python.exe to PATH*)
2. ดาวน์โหลด kit: `http://10.20.11.179:8791/kit/a2a-windows-kit.zip` หรือใช้ `windows-kit/` จาก repo
3. วางที่ `C:\a2a` → คลิกขวา `run.bat` → **Run as administrator** (ครั้งแรก เปิด firewall 8790)
4. ทดสอบ: `venv\Scripts\python talk.py "สวัสดี ผมส่งจาก Windows"`

## D. ตรวจทั้งวง

```bash
# จาก hub ไปหา peer ที่ลงทะเบียนแล้ว
cd ~/a2a && ./venv/bin/python call_peer.py --peer mac "ทดสอบจาก hub"
# ทะเบียน peer
curl -s http://10.20.11.179:8791/peers | jq .
```

## E. แก้ปัญหาที่เจอบ่อย

| อาการ | สาเหตุ/แก้ |
|---|---|
| 401 | token ไม่ตรง — เทียบ `a2a.env` ของ hub กับ `peer_tokens.json` |
| 400/406 | ลืม header `A2A-Version: 1.0` |
| peer ไม่โผล่ใน `peers.json` | เครื่อง peer ยังไม่ start หรือ firewall บล็อกขาออกไป :8791 |
| hub เรียก peer ไม่ติด | firewall ขาเข้า 8790 ของ peer ยังไม่เปิด (Windows: run as admin) |
| ตอบช้ามาก/ timeout | 9Router ตอบช้า — ตั้ง timeout ≥180s, เช็ก `systemctl status 9router` |
| 8790 ไม่เปิด / service restart ไม่หยุด (crash-loop) | มีไฟล์ชื่อ `a2a.py` ในโฟลเดอร์บังแพ็กเกจ `a2a` ของ SDK — เปลี่ยนชื่อเป็น `call_peer.py` แล้ว restart |
| `peers.json` ค้าง IP เก่า | รีสตาร์ท peer ให้รายงานตัวใหม่ หรือลบ entry นั้นทิ้ง |
