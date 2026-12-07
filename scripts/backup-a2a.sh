#!/bin/bash
# ดึงโค้ด A2A ที่ใช้งานจริงบน hub → อัปเดต repo นี้ → push GitHub
# ใช้: bash scripts/backup-a2a.sh           (dry-run: DRY=1 bash scripts/backup-a2a.sh)
set -euo pipefail

SRC="${A2A_SRC:-$HOME/a2a}"
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
REPO_SLUG="Jonathan13-IMAC/jonathanA2A-MAC"
TOKEN="${A2A_GH_TOKEN:-$(cat "$HOME/.git-a2a-token" 2>/dev/null || true)}"

cd "$REPO_DIR"

echo "1. sync จาก $SRC"
A2A_SRC="$SRC" python3 - <<'PY'
import os, shutil, pathlib
src = pathlib.Path(os.environ["A2A_SRC"])
dst = pathlib.Path("hub-linux")
skip_files = {"a2a.env", ".a2a_token", ".a2a_out_token", ".jt_key",
              "peer_tokens.json", "peers.json", "windows-kit.zip"}
skip_dirs = {"venv", "__pycache__", "windows-kit", ".git"}
copied = 0
for p in sorted(src.iterdir()):
    if p.is_dir():
        if p.name in skip_dirs:
            continue
        tgt = dst / p.name
        shutil.copytree(p, tgt, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    elif p.name not in skip_files and not p.name.endswith(".pyc"):
        shutil.copy2(p, dst / p.name)
    copied += 1
# ลบไฟล์ใน repo ที่ต้นทางไม่มีแล้ว (ยกเว้นของที่ repo เพิ่มเอง)
keep = {"a2a.env.example", "install-hub.sh"}
for f in dst.iterdir():
    if f.is_file() and not (src / f.name).exists() and f.name not in keep:
        f.unlink(); print("   removed stale:", f.name)
print("   synced items:", copied)
PY

# กัน secret หลุดผ่านไฟล์โค้ด (เช่น token ที่ hardcode ในสคริปต์)
python3 - <<'PY'
import re, pathlib
p = pathlib.Path("hub-linux/make-kit-env.py")
s = p.read_text()
s2 = re.sub(r"A2A_TOKEN=[A-Za-z0-9_\-]{6,}", "A2A_TOKEN=CHANGE_ME_SHARED_SECRET", s)
if s != s2:
    p.write_text(s2)
    print("   sanitized make-kit-env.py")
PY

# ตรวจว่าไม่มี secret หลุดเข้า staging ก่อน
echo "2. ตรวจ secret"
if git add -A && git diff --cached | grep -InE 'sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|A2A_(TOKEN|LLM_API_KEY)=[A-Za-z0-9_-]{12,}' | grep -v 'CHANGE_ME' ; then
  echo "❌ พบ secret ใน diff — ยกเลิก (git reset) แล้วแก้ก่อน"
  git reset >/dev/null
  exit 1
fi
echo "   ok ไม่พบ secret"

if [ "${DRY:-0}" = "1" ]; then
  echo "DRY: ไฟล์ที่จะเปลี่ยน:"; git status --short | head -40; git reset >/dev/null; exit 0
fi

if git diff --cached --quiet; then
  echo "ไม่มีการเปลี่ยนแปลง"
else
  echo "3. commit"
  git -c user.name="Thong Jonathan" -c user.email="thong@kbu.ac.th" \
      commit -m "backup: A2A hub $(date '+%Y-%m-%d %H:%M %Z')"
fi

echo "4. push"
if [ -n "$TOKEN" ]; then
  git push "https://x-access-token:${TOKEN}@github.com/${REPO_SLUG}.git" HEAD:main
else
  echo "⚠️  ไม่พบ token (ตั้ง A2A_GH_TOKEN หรือ ~/.git-a2a-token) — ลองใช้ credential ที่มีอยู่"
  git push origin HEAD:main
fi
echo "✅ เสร็จ: https://github.com/${REPO_SLUG}"
