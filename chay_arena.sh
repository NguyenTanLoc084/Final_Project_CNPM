#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "========================================================"
echo "  ARENA - Quản lý giải đấu Liên Quân Mobile (Sinh viên)"
echo "========================================================"

PY_CMD=""
for cmd in python3 python; do
  if command -v "$cmd" >/dev/null 2>&1; then
    if "$cmd" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>/dev/null; then
      PY_CMD="$cmd"
      break
    fi
  fi
done

if [ -z "$PY_CMD" ]; then
  echo "[LỖI] Không tìm thấy Python 3.11 trở lên. Vui lòng cài Python 3.11+ trước khi chạy."
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "Đang tạo môi trường ảo .venv..."
  "$PY_CMD" -m venv .venv
fi

echo "Đang kiểm tra và cài đặt thư viện..."
.venv/bin/python -m pip install -q -r requirements.txt

PORT=5000
if ! .venv/bin/python -c "import socket,sys; s=socket.socket(); r=s.connect_ex(('127.0.0.1',5000)); s.close(); sys.exit(0 if r!=0 else 1)"; then
  PORT=5001
fi

URL="http://127.0.0.1:${PORT}"
echo "Đang khởi động ARENA tại ${URL} (dừng bằng Ctrl+C)"
if command -v open >/dev/null 2>&1; then
  (sleep 1 && open "$URL") &
elif command -v xdg-open >/dev/null 2>&1; then
  (sleep 1 && xdg-open "$URL") &
fi

exec .venv/bin/python run.py --demo --port "$PORT"
