#!/usr/bin/env bash
# DocX 审单台 · 启动后端（前台）
# 用法：bash deploy/start.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

PY="${DOCX_PYTHON:-}"
if [ -z "$PY" ]; then
  if [ -x "$ROOT/.venv/bin/python" ]; then PY="$ROOT/.venv/bin/python"; else PY=python3; fi
fi

export DOCX_DATA="${DOCX_DATA:-$HOME/.docx-data}"
export DOCX_PORT="${DOCX_PORT:-8787}"
export DOCX_HOST="${DOCX_HOST:-127.0.0.1}"
export PYTHONIOENCODING=utf-8

echo "docx-api 启动中：${DOCX_HOST}:${DOCX_PORT}  数据根=${DOCX_DATA}"
cd "$ROOT/server"
exec "$PY" -X utf8 app.py
