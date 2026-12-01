#!/usr/bin/env bash
# DocX 审单台 · Linux/macOS 一键安装
# 用法：bash deploy/install.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${DOCX_PYTHON:-python3}"

echo "[1/3] 创建虚拟环境 .venv"
[ -d "$ROOT/.venv" ] || "$PY" -m venv "$ROOT/.venv"
VPY="$ROOT/.venv/bin/python"

echo "[2/3] 安装依赖"
"$VPY" -m pip install --upgrade pip
"$VPY" -m pip install -r "$ROOT/requirements.txt"

echo "[3/3] 建表与初始化 14 关技能卡"
PYTHONIOENCODING=utf-8 "$VPY" -X utf8 "$ROOT/deploy/init_db.py"

echo "安装完成。启动：bash deploy/start.sh"
