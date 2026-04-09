# IP 주소 변경 완료 보고서

## 🎯 변경 사항

외부 접근 주소 → **내부 IP 주소**로 변경

- ❌ 기존: `61.72.250.232:8001`
- ✅ 변경: `192.168.10.7:8001`

**이유**: 내부 네트워크에서 더 빠르고 안정적인 연결

---

## ✅ 변경된 파일 (4개)

### 1. WebSocket 클라이언트
**파일**: `src/services/websocket_client.py:43`

```python
# 변경 전
def __init__(self, url: str = "ws://61.72.250.232:8001/ws/tool"):

# 변경 후
def __init__(self, url: str = "ws://192.168.10.7:8001/ws/tool"):
```

**영향**: Tool이 FastAPI 서버에 WebSocket 연결 시 내부 IP 사용

---

### 2. Tractor 서비스
**파일**: `src/services/tractor_service.py:162`

```python
# 변경 전
fastapi_webhook_url = "http://61.72.250.232:8001/webhook/tractor"

# 변경 후
fastapi_webhook_url = "http://192.168.10.7:8001/webhook/tractor"
```

**영향**: Tractor Job 완료 시 내부 IP로 Webhook 전송

⚠️ **주의**: Tractor 렌더팜이 외부 네트워크에 있다면 외부 IP로 복원 필요

---

### 3. FTP 모니터링 스크립트
**파일**: `script/ftp_folder_monitor.py:28`

```python
# 변경 전
FASTAPI_WEBHOOK_URL = "http://61.72.250.232:8001/webhook/ftp-update"

# 변경 후
FASTAPI_WEBHOOK_URL = "http://192.168.10.7:8001/webhook/ftp-update"
```

**영향**: FTP 새 파일 발견 시 내부 IP로 Webhook 전송

---

### 4. 테스트 스크립트
**파일**: `script/test_websocket_client.py:82, 88`

```python
# 변경 전
http://61.72.250.232:8001/webhook/tractor
http://61.72.250.232:8001/webhook/ftp-update

# 변경 후
http://192.168.10.7:8001/webhook/tractor
http://192.168.10.7:8001/webhook/ftp-update
```

**영향**: 테스트 시 내부 IP 사용

---

## 🧪 테스트 방법

### 1. FastAPI 서버 상태 확인

```bash
# 서버에서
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

### 2. Tool 실행 테스트

```bash
cd /storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter
rez-env qt pyside6 python-3.13 -- python run_app.py
```

**출력 확인**:
```
[WebSocket] Initializing WebSocket client...
WebSocket 연결: ws://192.168.10.7:8001/ws/tool
✓ WebSocket 연결 성공
✓ 실시간 알림 활성화
```

### 3. Webhook 테스트

**Tractor Webhook**:
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"job_id":"test123","status":"completed","assets":["bg001"]}' \
  http://192.168.10.7:8001/webhook/tractor
```

**FTP Webhook**:
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"files":[{"asset":"bg001","type":"bg","date":"251120"}],"timestamp":"2025-11-20T10:00:00"}' \
  http://192.168.10.7:8001/webhook/ftp-update
```

---

## 📍 네트워크 구조

```
내부 네트워크 (192.168.x.x)
├─ FastAPI 서버: 192.168.10.7:8001
├─ Tool PC: 192.168.12.12
└─ Tractor 렌더팜: 192.168.10.11 (?)

외부 접근
└─ 61.72.250.232:8001 → 192.168.10.7:8001 (포트 포워딩)
```

---

## ⚠️ 중요 확인 사항

### Tractor 렌더팜 위치 확인 필요

**질문**: Tractor 렌더팜 서버(`192.168.10.11:80`)가 어디에 있나요?

1. **같은 내부 네트워크** → ✅ 현재 설정 유지 (`192.168.10.7`)
2. **외부 네트워크** → ❌ 외부 IP로 복원 필요 (`61.72.250.232`)

**복원 방법** (외부 네트워크인 경우):
```bash
# src/services/tractor_service.py:162 수정
fastapi_webhook_url = "http://61.72.250.232:8001/webhook/tractor"
```

---

## 📊 성능 개선 예상

내부 IP 사용 시:
- ✅ 지연시간 감소 (외부 라우팅 제거)
- ✅ 연결 안정성 향상
- ✅ 방화벽 문제 없음

---

## 🔄 롤백 방법

만약 문제가 생기면:

```bash
# 모든 파일에서 일괄 변경
cd /storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter

# 192.168.10.7 → 61.72.250.232 복원
grep -r "192.168.10.7:8001" .
# 위 파일들 수동 수정
```

---

**변경일**: 2025-11-20
**작업자**: Claude Code
**프로젝트**: Maya Texture Converter (TPM2)
