# Webhook 알림 방식 가이드 (Push)

## 🎯 개요

Tractor Job이 완료되면 **Tractor → Tool로 직접 알림**을 보내는 Push 방식입니다.

**폴링 대신 Webhook 사용**:
- ❌ **폴링 방식**: Tool이 5초마다 "완료됐어?" 물어봄 → 네트워크 부하
- ✅ **Push 방식**: Tractor가 완료 시 "끝났어!" 알림 보냄 → 효율적

---

## 📊 Polling vs Webhook 비교

| 항목 | Polling (기존) | Webhook (새로운 방식) |
|------|---------------|---------------------|
| **네트워크 트래픽** | ⚠️ 5초마다 API 호출 | ✅ 완료 시 1회만 호출 |
| **서버 부하** | ⚠️ 지속적인 쿼리 | ✅ 최소 부하 |
| **실시간성** | ⚠️ 최대 5초 지연 | ✅ 즉시 알림 (1초 이내) |
| **중간 상태** | ✅ QUEUED → RUNNING 표시 가능 | ❌ 완료/실패만 알림 |
| **구현 복잡도** | ✅ 간단 | ⚠️ HTTP 서버 필요 |
| **방화벽 문제** | ✅ 없음 (아웃바운드) | ⚠️ 인바운드 포트 열어야 함 |
| **여러 Job** | ⚠️ Job마다 쓰레드 필요 | ✅ 하나의 서버로 처리 |

---

## 🏗️ 아키텍처

```
┌──────────────────────────────────────────────────┐
│  Tractor Blade (렌더 노드)                        │
│                                                  │
│  Job Tasks 실행:                                 │
│    1. Copy bg001     ✓                           │
│    2. Scan bg001     ✓                           │
│    3. Copy bg002     ✓                           │
│    4. Scan bg002     ✓                           │
│    5. Notify Completion (Cleanup Task)           │
│         │                                        │
│         └─ curl POST → Tool Webhook              │
└──────────────────────────────────────────────────┘
                        │
          네트워크 (HTTP POST)
                        │
                        ▼
┌──────────────────────────────────────────────────┐
│  Maya Converter Tool (사용자 PC)                  │
│                                                  │
│  ┌────────────────────────────────┐             │
│  │ WebhookServer (QThread)        │             │
│  │  - 포트 8888 Listen            │             │
│  │  - POST /notify 수신           │             │
│  │  - JSON 파싱                   │             │
│  │  - Signal 발생                 │             │
│  └────────────────────────────────┘             │
│              │                                   │
│              │ job_completed Signal              │
│              ▼                                   │
│  ┌────────────────────────────────┐             │
│  │ UI (ConvertingTab)             │             │
│  │  - STATUS → "DONE"             │             │
│  │  - 완료 메시지 표시             │             │
│  │  - 히스토리 저장                │             │
│  └────────────────────────────────┘             │
└──────────────────────────────────────────────────┘
```

---

## 🔧 구현 상세

### 1. WebhookServer 클래스

**파일**: `src/services/webhook_server.py`

```python
from src.services.webhook_server import WebhookServer

# 서버 생성
server = WebhookServer(host="0.0.0.0", port=8888)

# Signal 연결
server.job_completed.connect(on_completed)
server.job_failed.connect(on_failed)

# 서버 시작
server.start()

# Webhook URL 확인
print(f"Webhook URL: {server.get_url()}")
# 출력: http://192.168.1.100:8888/notify
```

### 2. Tractor Cleanup Task

**파일**: `src/services/tractor_service.py` (수정됨)

```python
# Job 생성 시 webhook_url 전달
alf_path = tractor_service.create_copy_and_scan_job(
    asset_data=asset_data,
    priority=100,
    webhook_url="http://192.168.1.100:8888/notify"
)
```

**Alf 파일에 추가되는 Cleanup Task**:
```tcl
Task -title {Notify Completion} -cmds {
    Command {/bin/bash} {-c} {
        curl -X POST \
          -H "Content-Type: application/json; charset=UTF-8" \
          -d '{"job_id":"12345","status":"completed","assets":["bg001","bg002"],"timestamp":"2025-11-19 15:00:00"}' \
          http://192.168.1.100:8888/notify \
        || echo "Webhook notification failed"
    }
}
```

### 3. JSON 페이로드 형식

**Tractor → Tool**:
```json
{
  "job_id": "12345",
  "status": "completed",
  "message": "Job finished successfully",
  "assets": ["bg001", "bg002", "cam001"],
  "timestamp": "2025-11-19 14:30:00"
}
```

**Tool → Tractor (응답)**:
```json
{
  "status": "ok",
  "message": "Notification received"
}
```

---

## 💻 사용 예제

### 예제 1: 기본 사용 (간편 버전)

```python
from PySide6.QtWidgets import QApplication
from src.services.webhook_server import start_webhook_server
from src.services.tractor_service import TractorService

# 1. QApplication 생성
app = QApplication([])

# 2. Webhook 서버 시작
def on_completed(job_id, status, data):
    print(f"✓ Job {job_id} 완료!")
    print(f"Assets: {data['assets']}")
    app.quit()

server = start_webhook_server(port=8888, on_completed=on_completed)
server.start()

webhook_url = server.get_url()
print(f"Webhook URL: {webhook_url}")

# 3. Tractor Job 제출
tractor_service = TractorService()
job_id = tractor_service.create_and_submit_copy_scan_job(
    asset_data=[...],
    webhook_url=webhook_url  # ← Webhook URL 전달
)

print(f"Job {job_id} 제출됨. 완료 알림 대기 중...")

# 4. 이벤트 루프 실행 (알림 대기)
app.exec()
```

### 예제 2: UI 통합

```python
class ConvertingTab(QWidget):
    def __init__(self):
        super().__init__()

        # Webhook 서버 시작 (앱 시작 시 1회만)
        self.webhook_server = WebhookServer(port=8888)
        self.webhook_server.job_completed.connect(self.on_job_completed)
        self.webhook_server.job_failed.connect(self.on_job_failed)
        self.webhook_server.start()

        self.webhook_url = self.webhook_server.get_url()
        logger.info(f"Webhook 서버 시작: {self.webhook_url}")

    def on_tractor_convert_clicked(self):
        """Tractor 변환 버튼 클릭"""
        # Asset 데이터 수집
        asset_data = [...]

        # Job 제출 (Webhook URL 포함)
        job_id = tractor_service.create_and_submit_copy_scan_job(
            asset_data=asset_data,
            priority=100,
            webhook_url=self.webhook_url  # ← Webhook URL 전달
        )

        # UI 초기 상태 설정
        self.set_status(job_id, "QUEUED")

    @Slot(str, str, dict)
    def on_job_completed(self, job_id, status, data):
        """Webhook 알림 수신 → UI 업데이트"""
        logger.info(f"✓ Job {job_id} 완료!")

        # UI 업데이트
        self.set_status(job_id, "DONE")
        self.set_last_convert(job_id, data['timestamp'])

        # 히스토리 저장
        self.save_history(job_id, data)

        # 메시지 표시
        QMessageBox.information(
            self,
            "변환 완료",
            f"Job {job_id} 완료!\nAssets: {', '.join(data['assets'])}"
        )

    @Slot(str, str, dict)
    def on_job_failed(self, job_id, error_msg, data):
        """Job 실패 알림"""
        logger.error(f"✗ Job {job_id} 실패: {error_msg}")
        self.set_status(job_id, "FAILED")
```

---

## 🧪 테스트 방법

### 1. Webhook 서버 실행

```bash
# 테스트 스크립트 실행
rez-env python-3.13 pyside6 -- python examples/test_webhook_notification.py
```

**출력**:
```
================================================================================
   🔔 Webhook 알림 방식 테스트 (Push)
================================================================================

[1] Webhook 서버 시작...
✓ Webhook 서버 실행 중: http://192.168.1.100:8888/notify

대기 중... (Ctrl+C로 중지)
```

### 2. 수동으로 Webhook 호출 (다른 터미널)

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"job_id": "12345", "status": "completed", "message": "Test", "assets": ["bg001", "bg002"], "timestamp": "2025-11-19 15:00:00"}' \
  http://192.168.1.100:8888/notify
```

**응답**:
```json
{"status": "ok", "message": "Notification received"}
```

**Tool 출력**:
```
================================================================================
   ✅ Job 완료 알림 수신!
================================================================================
Job ID: 12345
Status: completed
Assets: ['bg001', 'bg002']
Timestamp: 2025-11-19 15:00:00
Message: Test
================================================================================
```

### 3. Health Check

```bash
# GET 요청으로 서버 상태 확인
curl http://192.168.1.100:8888/ping

# 응답: Webhook Server Running
```

---

## 🔒 네트워크 설정

### 1. 방화벽 포트 열기

```bash
# Rocky Linux (firewalld)
sudo firewall-cmd --permanent --add-port=8888/tcp
sudo firewall-cmd --reload

# 확인
sudo firewall-cmd --list-ports
```

### 2. Tractor Blade에서 접근 가능한지 확인

**Tractor Blade에서 테스트**:
```bash
# Blade 노드에서 실행
curl http://192.168.1.100:8888/ping
# 응답이 오면 OK
```

### 3. IP 주소 확인

```python
# WebhookServer가 자동으로 로컬 IP 반환
server = WebhookServer(port=8888)
print(server.get_url())
# 출력: http://192.168.1.100:8888/notify
```

---

## ⚙️ 고급 설정

### 1. 포트 번호 변경

```python
# 8888 대신 다른 포트 사용
server = WebhookServer(port=9000)
```

### 2. 모든 알림 수신 (디버깅용)

```python
@Slot(dict)
def on_any_notification(data):
    print(f"알림 수신: {data}")

server.notification_received.connect(on_any_notification)
```

### 3. 실패 알림 추가

**TractorService 수정** (실패 시에도 알림):
```python
# Cleanup Task를 "Failed 상태에서도 실행"으로 설정
cleanupTask.service = "All||failed"  # 실패해도 실행
```

---

## 🆚 두 방식 비교 및 권장사항

### Polling (기존)
```python
# 장점: 중간 상태 업데이트 (QUEUED → RUNNING)
# 단점: 5초마다 API 호출 (네트워크 부하)

monitor = monitor_job_simple(job_id=job_id, ...)
monitor.start()
```

### Webhook (새로운)
```python
# 장점: 효율적, 즉시 알림, 여러 Job 동시 처리
# 단점: 중간 상태 모름, 방화벽 설정 필요

server = start_webhook_server(port=8888, ...)
tractor_service.create_and_submit_copy_scan_job(..., webhook_url=url)
```

### 하이브리드 (권장!) 🌟

```python
# 최적의 방식: 두 가지 방법 조합

# 1. Webhook 서버 시작 (백그라운드)
webhook_server = WebhookServer(port=8888)
webhook_server.job_completed.connect(on_completed)
webhook_server.start()

# 2. Job 제출 (Webhook URL 포함)
job_id = tractor_service.create_and_submit_copy_scan_job(
    asset_data=asset_data,
    webhook_url=webhook_server.get_url()
)

# 3. 짧은 시간만 Polling (실시간 상태 표시)
monitor = monitor_job_simple(job_id=job_id, ...)
monitor.status_changed.connect(update_ui_status)  # QUEUED → RUNNING 표시
monitor.start()

# 4. 5분 후 Polling 중지 (Webhook만 대기)
QTimer.singleShot(300000, monitor.stop)  # 5분
```

**이점**:
- ✅ 처음 5분: 실시간 상태 업데이트 (Polling)
- ✅ 5분 후: Webhook만 대기 (효율적)
- ✅ 완료 알림: Webhook으로 즉시 수신 (확실함)

---

## 📝 Tractor Alf 예제

**Webhook 포함된 Alf 파일**:

```tcl
Job -title {[TPM2] FTP Copy & Scene Scan (2 assets)} -priority 100 -service {All} {
    Task -title {Process 2 assets} {
        # Asset 1
        Task -title {bg001} -serialsubtasks 1 {
            Task -title {Copy bg001} {
                Cmd {/bin/bash} {-c} {mkdir -p /show/TPM2/X_proxy/... && cp -rf ...}
                Task -title {Scan bg001} {
                    Cmd {/usr/autodesk/maya2025/bin/mayapy} {run_scan_scene.py} {/show/TPM2/X_proxy/.../bg001.mb}
                }
            }
        }

        # Asset 2
        Task -title {bg002} -serialsubtasks 1 {
            Task -title {Copy bg002} {
                Cmd {/bin/bash} {-c} {mkdir -p /show/TPM2/X_proxy/... && cp -rf ...}
                Task -title {Scan bg002} {
                    Cmd {/usr/autodesk/maya2025/bin/mayapy} {run_scan_scene.py} {/show/TPM2/X_proxy/.../bg002.mb}
                }
            }
        }

        # Cleanup Task (Webhook 알림)
        Task -title {Notify Completion} {
            Cmd {/bin/bash} {-c} {
                curl -X POST \
                  -H "Content-Type: application/json; charset=UTF-8" \
                  -d '{"job_id":"${JOB_ID}","status":"completed","assets":["bg001","bg002"],"timestamp":"$(date '+%Y-%m-%d %H:%M:%S')"}' \
                  http://192.168.1.100:8888/notify \
                || echo "Webhook notification failed"
            }
        }
    }
}
```

---

## 🐛 트러블슈팅

### 1. "Address already in use" 오류

```python
# 포트 변경
server = WebhookServer(port=9000)  # 8888 대신 9000

# 또는 기존 프로세스 종료
lsof -i :8888
kill -9 <PID>
```

### 2. Tractor에서 Webhook 호출 안 됨

```bash
# Blade 노드에서 직접 테스트
curl http://192.168.1.100:8888/ping

# 방화벽 확인
sudo firewall-cmd --list-ports

# 네트워크 연결 확인
ping 192.168.1.100
```

### 3. JSON 파싱 에러

**TractorService의 페이로드 확인**:
```python
# 이스케이프 처리 확인
payload_json = json.dumps(payload).replace('"', '\\"')
```

---

## 요약

**WebhookServer 구현 완료!** 🎉

- ✅ **HTTP 서버**: QThread 기반, 포트 8888
- ✅ **TractorService 수정**: `webhook_url` 파라미터 추가
- ✅ **Cleanup Task**: Job 완료 시 curl POST 전송
- ✅ **Signal 3개**: job_completed, job_failed, notification_received
- ✅ **테스트 스크립트**: `examples/test_webhook_notification.py`

**Polling보다 훨씬 효율적이고 즉각적인 알림 시스템!** 🚀
