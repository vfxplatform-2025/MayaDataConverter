#!/bin/bash
# Webhook Broadcast Server 시작 스크립트

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="${SCRIPT_DIR}/venv/webhook_broadcast/.webhook_broadcast_env/bin/python"
WEBHOOK_SCRIPT="${SCRIPT_DIR}/webhook_broadcast.py"

echo "🚀 Webhook Broadcast Server 시작..."
echo "   - Python: ${VENV_PYTHON}"
echo "   - Script: ${WEBHOOK_SCRIPT}"
echo "   - Port: 8002"
echo ""

# venv Python으로 실행
exec "${VENV_PYTHON}" "${WEBHOOK_SCRIPT}"
