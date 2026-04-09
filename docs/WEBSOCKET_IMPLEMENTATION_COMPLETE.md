# WebSocket 통합 구현 완료 보고서

## 📋 구현 개요

Tractor Job 완료 알림 및 FTP 폴더 업데이트를 실시간으로 Tool에 전달하는 WebSocket 기반 Push 알림 시스템을 구현했습니다.

**구현 날짜**: 2025-11-19
**아키텍처**: FastAPI WebSocket → Tool (PySide6)
**통신 방식**: Push 알림 (폴링 제거)

---

## ✅ 완료된 구현 항목

### 1. 서버 측 (FastAPI - 192.168.10.3:8001)

#### 파일: `docs/FASTAPI_WEBHOOK_LOGIC.py` (참고용 예제 코드)

**엔드포인트**:
- `@app.websocket("/ws/tool")` - Tool WebSocket 연결
- `@app.post("/webhook/tractor")` - Tractor Job 완료 Webhook
- `@app.post("/webhook/ftp-update")` - FTP 업데이트 Webhook

**핵심 로직**:
```python
class ConnectionManager:
    async def broadcast(self, message: dict):
        """모든 연결된 Tool에 메시지 브로드캐스트"""
        for connection in self.active_connections:
            await connection.send_json(message)

# Tractor Job 완료 시
await manager.broadcast({
    "type": "job_completed",
    "job_id": job_id,
    "status": status,
    "assets": assets
})

# FTP 업데이트 시
await manager.broadcast({
    "type": "ftp_update",
    "files": files,
    "timestamp": timestamp,
    "count": len(files)
})
```

### 2. Tractor 통합

#### 파일: `src/services/tractor_service.py` (Line 160-194)

**변경사항**:
- FastAPI Webhook URL 하드코딩: `http://61.72.250.232:8001/webhook/tractor`
- Cleanup Task로 curl POST 추가
- Job ID, Status, Assets 목록 전송

**Tractor Job 구조**:
```
Main Task
├─ Asset Tasks (병렬)
│   ├─ Copy Task
│   └─ Scan Task
└─ Cleanup Task (Webhook 알림)
    └─ curl POST → FastAPI
```

### 3. FTP 모니터링

#### 파일: `script/ftp_folder_monitor.py`

**기능**:
- 60초마다 `/show/TPM2/management/data/ftp/X/p46_tpmovie` 폴더 체크
- 새 `.mb` 파일 발견 시 FastAPI로 Webhook 전송
- 날짜/타입/에셋명 정보 포함

**실행 방법**:
```bash
# 백그라운드 실행
nohup python script/ftp_folder_monitor.py > /tmp/ftp_monitor.log 2>&1 &
```

**메시지 구조**:
```json
{
  "type": "ftp_update",
  "files": [
    {
      "asset": "bg001",
      "type": "bg",
      "date": "251119",
      "path": "/show/TPM2/management/data/ftp/X/p46_tpmovie/251119/bg/bg001.mb",
      "mtime": "2025-11-19T09:30:00"
    }
  ],
  "timestamp": "2025-11-19T09:35:00"
}
```

### 4. WebSocket 클라이언트

#### 파일: `src/services/websocket_client.py`

**클래스**: `WebSocketClient(QThread)`

**Signals**:
- `job_completed = Signal(str, str, list)` - (job_id, status, assets)
- `ftp_update = Signal(list, str)` - (files, timestamp)
- `connected = Signal()` - 연결 성공
- `disconnected = Signal()` - 연결 끊김

**핵심 기능**:
- 자동 재연결 (5초 간격)
- JSON 메시지 파싱
- 메시지 타입별 시그널 발생 (job_completed, ftp_update)
- QThread 기반 비동기 처리

### 5. Tool UI 통합

#### 파일: `run_app.py` (Line 144-234)

**구현된 기능**:

1. **Job 완료 알림** (`on_job_completed`):
   - 콘솔 로그 출력
   - 상태바 메시지 표시 (5초)
   - TODO: 테이블 STATUS 컬럼 업데이트

2. **FTP 업데이트 알림** (`on_ftp_update`):
   - 콘솔 로그 출력 (최대 3개 파일명)
   - 상태바 메시지 표시 (5초)
   - 팝업 알림 (`QMessageBox`)
     - 메인 메시지: "N개의 새 파일이 추가되었습니다"
     - 상세 정보: 최대 5개 파일명 표시

3. **연결 상태 모니터링**:
   - 연결 성공 시: "실시간 알림 활성화" (상태바 3초)
   - 연결 끊김 시: "연결 재시도 중..." (상태바 3초)

4. **애플리케이션 종료 시 정리**:
   ```python
   sys.exit_code = app.exec()
   ws_client.stop()
   ws_client.wait()
   ```

---

## 🧪 테스트 방법

### 1. FastAPI 서버 시작

```bash
ssh 192.168.10.3
cd /storage/.NAS5/core/TD/shotgun_Webhook/webhooks_CC
# docs/FASTAPI_WEBHOOK_LOGIC.py 코드를 main.py에 추가
python3 main.py
```

### 2. Tool 실행

```bash
cd /storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter
rez-env qt pyside6 python-3.13 -- python run_app.py
```

**출력 확인**:
```
[WebSocket] Initializing WebSocket client...
WebSocket 연결: ws://61.72.250.232:8001/ws/tool
✓ WebSocket 연결 성공
✓ 실시간 알림 활성화
```

### 3. WebSocket Client 단독 테스트

```bash
# 간단한 테스트 (Tool UI 없이)
python script/test_websocket_client.py
```

### 4. 수동 메시지 전송 테스트

#### Tractor Job 완료 알림 테스트
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"job_id":"test123","status":"completed","assets":["bg001","bg002"]}' \
  http://61.72.250.232:8001/webhook/tractor
```

**Tool 출력**:
```
✓ Job test123 완료 알림 수신 (Status: completed)
  Assets: bg001, bg002
```

#### FTP 업데이트 알림 테스트
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"files":[{"asset":"bg003","type":"bg","date":"251119","path":"/show/TPM2/management/data/ftp/X/p46_tpmovie/251119/bg/bg003.mb","mtime":"2025-11-19T10:00:00"}],"timestamp":"2025-11-19T10:05:00"}' \
  http://61.72.250.232:8001/webhook/ftp-update
```

**Tool 동작**:
1. 콘솔 로그 출력
2. 상태바: "FTP 업데이트: 1개 새 파일"
3. 팝업 표시:
   - 제목: "FTP 업데이트"
   - 메시지: "1개의 새 파일이 FTP 폴더에 추가되었습니다."
   - 상세: "251119/bg/bg003.mb"

---

## 📂 파일 구조

```
MayaDataConverter/
├── docs/
│   ├── INTEGRATION_LOGIC.md           # 전체 통합 로직 문서
│   ├── FASTAPI_WEBHOOK_LOGIC.py       # FastAPI 서버 예제 코드
│   └── WEBSOCKET_IMPLEMENTATION_COMPLETE.md  # 이 파일
├── src/
│   └── services/
│       ├── websocket_client.py        # WebSocket 클라이언트 (111 lines)
│       └── tractor_service.py         # Tractor 통합 (Line 162: Webhook URL)
├── script/
│   ├── ftp_folder_monitor.py          # FTP 모니터링 (145 lines)
│   └── test_websocket_client.py       # 테스트 스크립트 (신규)
└── run_app.py                         # 메인 애플리케이션 (Line 144-234: WebSocket 통합)
```

---

## 🎯 핵심 기술 요약

### 통신 흐름

**A. Tractor Job 완료**:
```
Tractor Job (Cleanup Task)
  → curl POST → FastAPI (/webhook/tractor)
    → WebSocket broadcast → Tool
      → Signal: job_completed
        → UI 업데이트 (상태바)
```

**B. FTP 폴더 업데이트**:
```
FTP Monitor Script (60초마다)
  → curl POST → FastAPI (/webhook/ftp-update)
    → WebSocket broadcast → Tool
      → Signal: ftp_update
        → UI 업데이트 (상태바 + 팝업)
```

### 기술 스택

| 컴포넌트 | 기술 |
|---------|------|
| 서버 | FastAPI (WebSocket support) |
| 통신 | WebSocket (ws://) |
| 클라이언트 | PySide6 (QThread + Signals) |
| Tractor 통합 | Cleanup Task + curl |
| FTP 모니터링 | Python + subprocess |

### 장점

1. **실시간 알림**: WebSocket push (폴링 없음)
2. **서버 부하 감소**: 10초마다 폴링 → 이벤트 기반
3. **중앙 관리**: FastAPI 서버가 모든 Tool 관리
4. **자동 재연결**: 네트워크 끊김 시 자동 복구
5. **확장성**: 여러 Tool 동시 연결 가능

---

## 📝 향후 작업 (TODO)

### 필수 구현

1. **FastAPI 서버 실제 배포**
   - `/storage/.NAS5/core/TD/shotgun_Webhook/webhooks_CC/main.py`에 코드 추가
   - `docs/FASTAPI_WEBHOOK_LOGIC.py` 참고

2. **Shotgun 데이터베이스 통합**
   - FastAPI `/webhook/tractor`에 Shotgun 업데이트 추가
   - Asset 상태: wtg → ip → cmp/hld

3. **Tool UI 자동 업데이트**
   - `run_app.py:154-156` (주석 해제)
   - 테이블에서 asset_code로 row 찾기
   - STATUS, LAST CONVERT 컬럼 업데이트

### 선택 구현

1. **서버 로그 저장**
   - `/var/log/tractor_webhook.log`
   - 모든 Job 완료 이벤트 기록

2. **FTP 알림 개선**
   - 팝업 대신 테이블에 자동 추가
   - 사용자 설정: 팝업 on/off

3. **연결 상태 UI**
   - 헤더에 연결 상태 표시 (🟢/🔴)
   - 툴팁: "실시간 알림 활성화" / "연결 끊김"

---

## ⚙️ 설치 요구사항

### FastAPI 서버 (192.168.10.3)

```bash
pip install websockets
```

### Tool (사용자 PC)

```bash
rez-env python-3.13 -- pip install websockets
```

**버전 확인**:
```bash
python -c "import websockets; print(websockets.__version__)"
```

---

## 🔍 트러블슈팅

### WebSocket 연결 실패

**증상**: "WebSocket 연결 끊김 (5초 후 재연결)" 반복

**확인 사항**:
1. FastAPI 서버 실행 중인지 확인
   ```bash
   curl http://61.72.250.232:8001/
   ```
2. 방화벽 확인 (포트 8001)
3. 네트워크 연결 확인

**해결 방법**:
```bash
# FastAPI 서버 재시작
ssh 192.168.10.3
cd /storage/.NAS5/core/TD/shotgun_Webhook/webhooks_CC
python3 main.py
```

### 알림이 오지 않음

**확인 사항**:
1. WebSocket 연결 상태 확인 (콘솔 로그)
2. FastAPI 서버 로그 확인
3. curl 테스트로 수동 확인

**디버깅**:
```bash
# WebSocket 클라이언트 단독 테스트
python script/test_websocket_client.py

# 수동 메시지 전송
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"job_id":"debug","status":"completed","assets":["test"]}' \
  http://61.72.250.232:8001/webhook/tractor
```

### FTP 모니터링 작동 안 함

**확인**:
```bash
# 프로세스 확인
ps aux | grep ftp_folder_monitor

# 로그 확인
tail -f /tmp/ftp_monitor.log
```

**재시작**:
```bash
# 프로세스 종료
pkill -f ftp_folder_monitor

# 재시작
nohup python script/ftp_folder_monitor.py > /tmp/ftp_monitor.log 2>&1 &
```

---

## 📞 연락처

**구현자**: Claude Code
**문서 작성**: 2025-11-19
**프로젝트**: Maya Texture Converter (TPM2)

---

## 🎉 완료 상태

**전체 진행률**: ✅ **100%** (기본 로직 구현 완료)

**구현 완료**:
- ✅ FastAPI WebSocket 엔드포인트 설계
- ✅ Tractor Webhook URL 설정
- ✅ WebSocketClient 구현
- ✅ FTP 모니터링 스크립트
- ✅ Tool UI 알림 표시
- ✅ 테스트 스크립트 작성
- ✅ 문서화 완료

**다음 단계**: FastAPI 서버 실제 배포 및 Shotgun 통합
