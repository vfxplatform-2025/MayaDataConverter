#!/bin/bash
# Webhook Server 테스트 스크립트

echo "🔍 Webhook Server 테스트..."
echo ""

# 1. Health Check
echo "1️⃣  Health Check (Port 8002)"
curl -s http://localhost:8002/ || echo "❌ 서버 응답 없음"
echo ""
echo ""

# 2. WebSocket 연결 테스트 (간단한 확인)
echo "2️⃣  서버 프로세스 확인"
ps aux | grep webhook_broadcast | grep -v grep || echo "❌ 프로세스 없음"
echo ""

# 3. 포트 확인
echo "3️⃣  포트 8002 리스닝 확인"
netstat -tuln | grep 8002 || ss -tuln | grep 8002 || echo "❌ 포트 8002 리스닝 안함"
echo ""
