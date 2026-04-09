# FastAPI 서버 WebSocket 설정 가이드

## 🎯 목표

FastAPI 웹훅 서버에 WebSocket 기능을 추가하여 Tool에 실시간 알림 전송

---

## 📍 서버 정보

- **서버 IP**: `192.168.10.7`
- **외부 접근**: `61.72.250.232:8001`
- **서버 파일**: `/core/TD/shotgun_Webhook/webhooks/main.py`

---

## 🔧 Step 1: 서버 접속

```bash
ssh 192.168.10.7
cd /core/TD/shotgun_Webhook/webhooks
```

---

## 🔧 Step 2: 현재 서버 상태 확인

### 실행 중인 프로세스 확인

```bash
ps aux | grep main.py
```

**출력 예시**:
```
user  12345  0.5  1.2  python3 main.py
```

### 포트 확인

```bash
netstat -tlnp | grep 8001
```

**출력 예시**:
```
tcp    0    0 0.0.0.0:8001    0.0.0.0:*    LISTEN    12345/python3
```

---

## 🔧 Step 3: 백업 생성

```bash
# 날짜/시간 포함 백업
cp main.py main.py.backup_$(date +%Y%m%d_%H%M%S)

# 백업 확인
ls -lh main.py*
```

**출력 예시**:
```
-rw-r--r-- 1 user user 15K Nov 20 10:30 main.py
-rw-r--r-- 1 user user 15K Nov 20 10:30 main.py.backup_20251120_103000
```

---

## 🔧 Step 4: 추가할 코드 복사

**파일**: `docs/FASTAPI_WEBSOCKET_ADDON.py`

### 방법 1: 직접 복사/붙여넣기

1. `docs/FASTAPI_WEBSOCKET_ADDON.py` 파일 열기
2. `# ============================================` 이후 모든 코드 복사
3. `main.py` 파일 끝에 붙여넣기

### 방법 2: 파일로 전송 후 병합

```bash
# 로컬에서 서버로 전송
scp docs/FASTAPI_WEBSOCKET_ADDON.py 192.168.10.7:/tmp/

# 서버에서 병합
ssh 192.168.10.7
cat /tmp/FASTAPI_WEBSOCKET_ADDON.py >> /core/TD/shotgun_Webhook/webhooks/main.py
```

---

## 🔧 Step 5: 코드 추가 확인

### Import 섹션 확인

`main.py` 상단에 다음이 있는지 확인:

```python
from fastapi import WebSocket
from typing import List
import json
```

없으면 추가하세요.

### 추가된 내용 확인

`main.py` 끝부분에 다음이 추가되었는지 확인:

```bash
tail -n 50 main.py
```

**확인 항목**:
- `class ConnectionManager` ✓
- `@app.websocket("/ws/tool")` ✓
- `@app.post("/webhook/tractor")` ✓
- `@app.post("/webhook/ftp-update")` ✓

---

## 🔧 Step 6: 서버 재시작

### 1. 기존 서버 중지

```bash
# PID 확인
ps aux | grep main.py

# 프로세스 종료
pkill -f "python.*main.py"

# 종료 확인 (아무것도 출력 안 되면 OK)
ps aux | grep main.py
```

### 2. 서버 재시작

```bash
cd /core/TD/shotgun_Webhook/webhooks

# 백그라운드 실행 (로그 저장)
nohup python3 main.py > /tmp/webhook.log 2>&1 &

# 프로세스 확인
ps aux | grep main.py
```

**출력 예시**:
```
user  23456  1.5  1.8  python3 main.py
```

---

## 🔧 Step 7: 서버 로그 확인

```bash
# 실시간 로그 보기
tail -f /tmp/webhook.log
```

**정상 작동 시 출력**:
```
INFO:     Started server process [23456]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8001
```

**Ctrl+C로 로그 보기 종료**

---

## 🧪 Step 8: 테스트

### 8-1. 서버 상태 확인

```bash
curl http://192.168.10.7:8001/webhook/status
```

**예상 출력**:
```json
{
  "status": "running",
  "active_connections": 0,
  "endpoints": {
    "websocket": "/ws/tool",
    "tractor_webhook": "/webhook/tractor",
    "ftp_webhook": "/webhook/ftp-update"
  }
}
```

### 8-2. Tractor Webhook 테스트

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"job_id":"test123","status":"completed","assets":["bg001","bg002"]}' \
  http://192.168.10.7:8001/webhook/tractor
```

**예상 출력**:
```json
{
  "status": "ok",
  "message": "Job test123 notification sent",
  "broadcasted_to": 0
}
```

**서버 로그 확인** (`tail -f /tmp/webhook.log`):
```
============================================================
✓ Tractor Webhook 수신
  - Job ID: test123
  - Status: completed
  - Assets: bg001, bg002
============================================================
📢 브로드캐스트: 0개 클라이언트에게 전송
   메시지 타입: job_completed
```

### 8-3. FTP Webhook 테스트

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"files":[{"asset":"bg003","type":"bg","date":"251120"}],"timestamp":"2025-11-20T10:00:00"}' \
  http://192.168.10.7:8001/webhook/ftp-update
```

**예상 출력**:
```json
{
  "status": "ok",
  "message": "1 files notification sent",
  "broadcasted_to": 0
}
```

---

## ✅ 완료 확인 체크리스트

- [ ] 서버 백업 생성 완료
- [ ] WebSocket 코드 추가 완료
- [ ] 서버 재시작 성공
- [ ] `/webhook/status` 엔드포인트 응답 확인
- [ ] `/webhook/tractor` 테스트 성공
- [ ] `/webhook/ftp-update` 테스트 성공
- [ ] 서버 로그에 브로드캐스트 메시지 출력 확인

---

## 🐛 문제 해결

### 서버 시작 실패

**증상**: `python3 main.py` 실행 시 오류

**확인**:
```bash
python3 main.py
# 오류 메시지 확인
```

**일반적인 오류**:
1. **Import 오류**: `ModuleNotFoundError: No module named 'websockets'`
   ```bash
   pip3 install websockets
   ```

2. **Port 이미 사용 중**: `Address already in use`
   ```bash
   pkill -f "python.*main.py"
   # 또는
   lsof -ti:8001 | xargs kill
   ```

3. **문법 오류**: `SyntaxError`
   - 백업에서 복원: `cp main.py.backup_* main.py`
   - 코드 다시 추가

### WebSocket 연결 실패

**Tool에서** `WebSocket 연결 끊김` 반복

**확인**:
```bash
# 방화벽 확인
firewall-cmd --list-ports

# 8001 포트 열기 (필요 시)
firewall-cmd --add-port=8001/tcp --permanent
firewall-cmd --reload
```

### Webhook 응답 없음

**curl 테스트 시 응답 없음**

**확인**:
```bash
# 서버 로그 확인
tail -n 100 /tmp/webhook.log

# 서버 프로세스 확인
ps aux | grep main.py

# 포트 리스닝 확인
netstat -tlnp | grep 8001
```

---

## 📞 다음 단계

서버 설정이 완료되면:

1. **Tool 테스트** (`192.168.12.12`)
   ```bash
   rez-env qt pyside6 python-3.13 -- python run_app.py
   ```

2. **WebSocket 연결 확인**
   - Tool 콘솔: `✓ WebSocket 연결 성공`
   - 서버 로그: `✓ WebSocket 연결: 총 1개 클라이언트`

3. **실시간 알림 테스트**
   - 서버에서 curl로 webhook 전송
   - Tool에서 알림 수신 확인

---

**작성일**: 2025-11-20
**서버**: 192.168.10.7
**프로젝트**: Maya Texture Converter (TPM2)
