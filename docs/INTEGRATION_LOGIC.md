# 통합 로직 (간단 버전)

## ✅ 구현 상태

### 완료된 항목
- ✅ FastAPI WebSocket 엔드포인트 (`/ws/tool`)
- ✅ Tractor Webhook 엔드포인트 (`/webhook/tractor`)
- ✅ FTP 업데이트 Webhook 엔드포인트 (`/webhook/ftp-update`)
- ✅ WebSocketClient 구현 (`src/services/websocket_client.py`)
- ✅ TractorService Webhook URL 설정 (`src/services/tractor_service.py:162`)
- ✅ FTP 폴더 모니터링 스크립트 (`script/ftp_folder_monitor.py`)
- ✅ Tool UI 알림 표시 (상태바 + 팝업)
- ✅ 연결 상태 모니터링 및 자동 재연결

### 향후 추가 예정
- ⏳ Shotgun 데이터베이스 업데이트
- ⏳ 테이블 UI 자동 업데이트 (STATUS 컬럼)
- ⏳ 서버 로그 저장

---

## 🎯 전체 흐름

### A. Tractor Job 완료 알림

```
1. Tool 시작
   └─ WebSocket 연결: ws://61.72.250.232:8001/ws/tool

2. Tractor Job 제출
   └─ Cleanup Task: curl POST → http://61.72.250.232:8001/webhook/tractor

3. FastAPI 서버
   ├─ Shotgun 업데이트 (나중에 추가)
   └─ WebSocket 브로드캐스트 → 모든 Tool

4. Tool
   └─ WebSocket 수신 → UI 업데이트
```

### B. FTP 폴더 업데이트 알림 (신규!)

```
1. FTP 폴더 모니터링 스크립트 (백그라운드 실행)
   └─ 60초마다 /show/TPM2/management/data/ftp/X/p46_tpmovie 체크

2. 새 파일 발견 시
   └─ curl POST → http://61.72.250.232:8001/webhook/ftp-update

3. FastAPI 서버
   └─ WebSocket 브로드캐스트 → 모든 Tool

4. Tool
   └─ WebSocket 수신 → 알림 표시 (팝업 또는 상태바)
```

---

## 📋 구현 파일

### 1. FastAPI 서버 (`192.168.10.3`)

**파일**: `/storage/.NAS5/core/TD/shotgun_Webhook/webhooks_CC/main.py`

**추가할 코드**: `docs/FASTAPI_WEBHOOK_LOGIC.py` 참고

**핵심**:
- `@app.websocket("/ws/tool")` - Tool 연결
- `@app.post("/webhook/tractor")` - Tractor Webhook 수신
- `manager.broadcast()` - 모든 Tool에 알림 전송

---

### 2. TractorService

**파일**: `src/services/tractor_service.py`

**변경사항**:
- Line 162: FastAPI URL 하드코딩 (`http://61.72.250.232:8001/webhook/tractor`)
- webhook_url 파라미터 제거 (필요 없음)

---

### 3. WebSocketClient

**파일**: `src/services/websocket_client.py` (신규)

**핵심**:
- `WebSocketClient(QThread)` 클래스
- `job_completed` Signal (job_id, status, assets)
- 자동 재연결 (5초 간격)

---

## 🔧 Tool에서 사용 방법

### ✅ 구현 완료 (run_app.py)

**실제 구현된 코드** (run_app.py:144-234):

```python
from src.services.websocket_client import WebSocketClient

# WebSocket client 초기화
ws_client = WebSocketClient()

# Job 완료 시그널 연결
def on_job_completed(job_id: str, status: str, assets: list):
    """Tractor Job 완료 알림 수신"""
    print(f"✓ Job {job_id} 완료 알림 수신 (Status: {status})")
    print(f"  Assets: {', '.join(assets)}")

    # 상태바 메시지 표시
    if hasattr(window, 'statusBar'):
        window.statusBar().showMessage(
            f"✓ Job {job_id} 완료: {len(assets)}개 assets", 5000
        )

# FTP 업데이트 시그널 연결
def on_ftp_update(files: list, timestamp: str):
    """FTP 폴더 업데이트 알림 수신"""
    print(f"✓ FTP 업데이트 알림 수신: {len(files)}개 파일")
    for f in files[:3]:
        print(f"  - {f.get('date')}/{f.get('type')}/{f.get('asset')}.mb")

    # 상태바 메시지 표시
    if hasattr(window, 'statusBar'):
        window.statusBar().showMessage(
            f"✓ FTP 업데이트: {len(files)}개 새 파일", 5000
        )

    # 팝업 알림 표시
    msg = QMessageBox(window)
    msg.setIcon(QMessageBox.Information)
    msg.setWindowTitle("FTP 업데이트")
    msg.setText(f"{len(files)}개의 새 파일이 FTP 폴더에 추가되었습니다.")

    # 파일 목록 요약
    detail_lines = []
    for f in files[:5]:
        detail_lines.append(f"{f.get('date')}/{f.get('type')}/{f.get('asset')}.mb")
    if len(files) > 5:
        detail_lines.append(f"... 외 {len(files)-5}개")
    msg.setDetailedText("\n".join(detail_lines))

    msg.setStandardButtons(QMessageBox.Ok)
    msg.show()

# 연결 상태 시그널
def on_connected():
    print("✓ WebSocket 연결 성공")
    if hasattr(window, 'statusBar'):
        window.statusBar().showMessage("✓ 실시간 알림 활성화", 3000)

def on_disconnected():
    print("⚠ WebSocket 연결 끊김 (5초 후 재연결)")
    if hasattr(window, 'statusBar'):
        window.statusBar().showMessage("⚠ 연결 재시도 중...", 3000)

# 시그널 연결
ws_client.job_completed.connect(on_job_completed)
ws_client.ftp_update.connect(on_ftp_update)
ws_client.connected.connect(on_connected)
ws_client.disconnected.connect(on_disconnected)

# WebSocket 클라이언트 시작
ws_client.start()

# 애플리케이션 종료 시 정리
sys.exit_code = app.exec()
ws_client.stop()
ws_client.wait()
```

**구현된 기능**:
- ✅ Tractor Job 완료 알림 수신 및 상태바 표시
- ✅ FTP 업데이트 알림 수신 및 팝업 표시
- ✅ 연결 상태 모니터링 및 자동 재연결
- ✅ 애플리케이션 종료 시 WebSocket 정리

---

## ✅ 설치 필요

### FastAPI 서버 (192.168.10.3)

```bash
pip install websockets
```

### Tool (사용자 PC)

```bash
rez-env python-3.13 -- pip install websockets
```

---

## 🧪 테스트 방법

### 1. FastAPI 서버 시작

```bash
ssh 192.168.10.3
cd /storage/.NAS5/core/TD/shotgun_Webhook/webhooks_CC
python3 main.py
```

### 2. Tool 실행

```bash
rez-env qt pyside6 python-3.13 -- python src/main.py
```

**출력**:
```
WebSocket 연결: ws://61.72.250.232:8001/ws/tool
✓ WebSocket 연결 성공
```

### 3. 수동 테스트 (FastAPI에 직접 POST)

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"job_id":"test123","status":"completed","assets":["bg001","bg002"]}' \
  http://61.72.250.232:8001/webhook/tractor
```

**Tool 출력**:
```
✓ Job test123 완료 알림 수신
Assets: ['bg001', 'bg002']
```

---

## 📝 향후 개선 사항

### FastAPI 서버

1. **Shotgun 연결 및 업데이트** (TODO)
   ```python
   # /webhook/tractor 엔드포인트에 추가
   sg = Shotgun(...)
   sg.update("Asset", asset_id, {"sg_convert_status": "cmp"})
   ```

2. **로그 저장** (TODO)
   ```python
   with open("/var/log/tractor_webhook.log", "a") as f:
       f.write(f"{datetime.now()} - Job {job_id} completed\n")
   ```

### Tool

1. **UI 업데이트 로직** (TODO)
   - 테이블에서 asset_code로 row 찾기
   - STATUS 컬럼 업데이트
   - LAST CONVERT 시간 업데이트
   - 구현 위치: `run_app.py:154-156` (주석 처리됨)

2. **Shotgun 재조회** (선택사항)
   ```python
   # FastAPI가 이미 업데이트했으니,
   # 필요하면 Shotgun에서 최신 데이터 가져오기
   asset = sg_service.find_asset_by_code(asset_code)
   ```

---

## 🎯 핵심 정리

**3개 컴포넌트**:
1. ✅ FastAPI 서버 (중앙 관리)
2. ✅ TractorService (Webhook URL 설정)
3. ✅ WebSocketClient (실시간 알림 수신)

**동작 방식**:
```
Tractor → FastAPI → WebSocket → Tool
           ↓
        Shotgun
```

**장점**:
- 폴링 없음 (서버 부하 ↓)
- 실시간 알림 (즉시 반영)
- Tool 꺼져도 Shotgun 업데이트됨
