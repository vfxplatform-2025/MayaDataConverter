# Tractor Job 모니터링 가이드

## 개요

Tractor Job 제출 후 완료 여부를 확인하는 2가지 방법과 UI 통합 예제입니다.

---

## 📋 목차

1. [Method 1: TractorJobMonitor (Polling)](#method-1-tractorjobmonitor-polling)
2. [Method 2: Cleanup Task (Notification)](#method-2-cleanup-task-notification)
3. [UI 통합 예제](#ui-통합-예제)
4. [비교 및 권장사항](#비교-및-권장사항)

---

## Method 1: TractorJobMonitor (Polling)

### 개요
- **방식**: Python QThread로 주기적으로 Tractor Query API 호출
- **장점**: 실시간 상태 업데이트, 진행률 표시 가능
- **단점**: 네트워크 트래픽 발생, 폴링 간격 조정 필요

### 구현 파일
`src/services/tractor_monitor.py` (이미 구현 완료)

### 사용 예제

```python
from src.services.tractor_monitor import TractorJobMonitor, monitor_job_simple

# 방법 1: 직접 사용
monitor = TractorJobMonitor(
    job_id="12345",
    engine_host="192.168.10.11:80",
    poll_interval=5  # 5초마다 체크
)

# Signal 연결
monitor.job_completed.connect(on_job_completed)
monitor.job_failed.connect(on_job_failed)
monitor.status_changed.connect(on_status_changed)

# 모니터링 시작
monitor.start()

# 방법 2: 헬퍼 함수 사용 (간편)
def handle_completed(job_id, status):
    print(f"✓ Job {job_id} 완료: {status}")

def handle_failed(job_id, error):
    print(f"✗ Job {job_id} 실패: {error}")

monitor = monitor_job_simple(
    job_id="12345",
    on_completed=handle_completed,
    on_failed=handle_failed
)
monitor.start()
```

### Signal 설명

| Signal | Parameters | 설명 |
|--------|-----------|------|
| `job_completed` | (job_id: str, status: str) | Job 완료 시 (status: done, completed) |
| `job_failed` | (job_id: str, error_msg: str) | Job 실패 시 (status: error, killed, failed) |
| `status_changed` | (job_id: str, old_status: str, new_status: str) | 상태 변경 시 (active, blocked 등) |

### 중지 방법

```python
# 모니터링 중지
monitor.stop()
monitor.wait()  # 쓰레드 종료 대기
```

---

## Method 2: Cleanup Task (Notification)

### 개요
- **방식**: Tractor Job의 마지막에 Cleanup Task 추가하여 완료 시 알림
- **장점**: 폴링 없음, 서버 부하 최소화, 정확한 완료 시점
- **단점**: 중간 상태 업데이트 불가, 실패 시 알림 안 올 수 있음

### 구현 방법

#### A. 완료 마커 파일 생성 방식

`TractorService.create_copy_and_scan_job()` 수정:

```python
def create_copy_and_scan_job(
    self,
    asset_data: List[Dict],
    priority: int = 100,
    completion_marker: Optional[str] = None  # 추가
) -> Optional[str]:
    # ... (기존 코드)

    # 각 Asset Task 추가 후 ...
    for asset in asset_data:
        # ... (Copy, Scan Task 생성)
        mainTask.addChild(assetTask)

    # ✨ Cleanup Task 추가 (모든 Asset 완료 후 실행)
    if completion_marker:
        cleanupTask = self.author.Task(title="Job Completion Notification")
        cleanupCmd = self.author.Command()
        cleanupCmd.argv = [
            "/bin/bash", "-c",
            f"echo 'Job completed at' $(date) > {completion_marker}"
        ]
        cleanupTask.addCommand(cleanupCmd)
        mainTask.addChild(cleanupTask)  # 마지막에 추가

    # Alf 파일 저장 ...
```

#### UI에서 사용:

```python
import os
from PySide6.QtCore import QTimer

# 1. 완료 마커 파일 경로 생성
marker_file = f"/tmp/tractor_job_{job_id}_completed.txt"

# 2. Tractor Job 제출
tractor_service = TractorService()
job_id = tractor_service.create_and_submit_copy_scan_job(
    asset_data=selected_assets,
    completion_marker=marker_file
)

# 3. 파일 감시 타이머 설정
def check_completion():
    if os.path.exists(marker_file):
        print(f"✓ Job {job_id} 완료!")
        timer.stop()
        os.remove(marker_file)  # 파일 삭제
        # UI 업데이트 ...

timer = QTimer()
timer.timeout.connect(check_completion)
timer.start(5000)  # 5초마다 체크
```

#### B. Google Chat Webhook 알림 방식

더 실시간성이 필요하면 webhook 사용:

```python
# Cleanup Task에서 webhook 호출
cleanupCmd.argv = [
    "/bin/bash", "-c",
    f"""
    curl -X POST \
      -H "Content-Type: application/json; charset=UTF-8" \
      -d '{{"text": "✅ Tractor Job {job_id} 완료: {len(asset_data)} assets"}}' \
      "{WEBHOOK_URL}"
    """
]
```

Tool에서는 webhook 서버를 띄워서 수신:

```python
from PySide6.QtCore import QThread
import http.server

class WebhookServer(QThread):
    job_completed = Signal(str)  # job_id

    def run(self):
        # Simple HTTP server to receive webhook
        # ... (구현 생략, 필요시 작성)
```

---

## UI 통합 예제

### 완전한 워크플로우 (Converting Mode)

```python
# src/ui/converting_tab.py (예제)

from PySide6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QTreeWidget
from PySide6.QtCore import Slot, QTimer
from src.services.tractor_service import TractorService
from src.services.tractor_monitor import monitor_job_simple
import logging

logger = logging.getLogger(__name__)


class ConvertingTab(QWidget):
    def __init__(self):
        super().__init__()
        self.tractor_service = TractorService(user="chulho", project="TPM2")
        self.active_monitors = {}  # {job_id: monitor}
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Tree Widget (FTP 파일 목록)
        self.tree_widget = QTreeWidget()
        layout.addWidget(self.tree_widget)

        # Tractor 변환 버튼
        self.btn_tractor_convert = QPushButton("Tractor 변환")
        self.btn_tractor_convert.clicked.connect(self.on_tractor_convert_clicked)
        layout.addWidget(self.btn_tractor_convert)

    @Slot()
    def on_tractor_convert_clicked(self):
        """Tractor 변환 버튼 클릭 핸들러"""
        # 1. Tree Widget에서 선택된 아이템 가져오기
        selected_items = self.tree_widget.selectedItems()

        if not selected_items:
            logger.warning("선택된 파일이 없습니다.")
            return

        # 2. Asset 데이터 구성
        asset_data = []
        for item in selected_items:
            # Tree Widget의 데이터 구조에 따라 조정 필요
            asset_name = item.text(0)  # 예: "bg001"
            scene_path = item.data(0, Qt.UserRole)  # 예: Full path 저장
            asset_type = item.text(1)  # 예: "bg"

            asset_data.append({
                'asset': asset_name,
                'scene_path': scene_path,
                'type': asset_type
            })

        logger.info(f"선택된 Asset: {len(asset_data)}개")

        # 3. Tractor Job 제출
        job_id = self.tractor_service.create_and_submit_copy_scan_job(
            asset_data=asset_data,
            priority=100
        )

        if not job_id:
            logger.error("✗ Tractor Job 제출 실패")
            return

        logger.info(f"✓ Tractor Job 제출 완료: {job_id}")

        # 4. Job 모니터링 시작
        self.start_job_monitoring(job_id)

        # 5. UI 상태 업데이트 (QUEUED 상태로 변경)
        for item in selected_items:
            item.setText(3, "QUEUED")  # STATUS 컬럼
            item.setData(0, Qt.UserRole + 1, job_id)  # Job ID 저장

    def start_job_monitoring(self, job_id: str):
        """Job 모니터링 시작"""
        monitor = monitor_job_simple(
            job_id=job_id,
            on_completed=lambda jid, status: self.on_job_completed(jid, status),
            on_failed=lambda jid, error: self.on_job_failed(jid, error),
            poll_interval=5
        )

        monitor.status_changed.connect(
            lambda jid, old, new: self.on_status_changed(jid, old, new)
        )

        monitor.start()
        self.active_monitors[job_id] = monitor

        logger.info(f"✓ Job 모니터링 시작: {job_id}")

    @Slot(str, str)
    def on_job_completed(self, job_id: str, status: str):
        """Job 완료 핸들러"""
        logger.info(f"✓ Job {job_id} 완료: {status}")

        # UI에서 해당 Job ID를 가진 아이템 찾기
        for i in range(self.tree_widget.topLevelItemCount()):
            item = self.tree_widget.topLevelItem(i)
            item_job_id = item.data(0, Qt.UserRole + 1)

            if item_job_id == job_id:
                item.setText(3, "DONE")  # STATUS 컬럼
                item.setText(4, datetime.now().strftime("%Y-%m-%d %H:%M"))  # LAST CONVERT

        # 모니터 정리
        if job_id in self.active_monitors:
            self.active_monitors[job_id].stop()
            self.active_monitors[job_id].wait()
            del self.active_monitors[job_id]

        # Google Chat 알림 (선택사항)
        # self.send_google_chat_notification(job_id, "completed")

    @Slot(str, str)
    def on_job_failed(self, job_id: str, error_msg: str):
        """Job 실패 핸들러"""
        logger.error(f"✗ Job {job_id} 실패: {error_msg}")

        # UI 업데이트
        for i in range(self.tree_widget.topLevelItemCount()):
            item = self.tree_widget.topLevelItem(i)
            item_job_id = item.data(0, Qt.UserRole + 1)

            if item_job_id == job_id:
                item.setText(3, "FAILED")  # STATUS 컬럼

        # 모니터 정리
        if job_id in self.active_monitors:
            self.active_monitors[job_id].stop()
            self.active_monitors[job_id].wait()
            del self.active_monitors[job_id]

    @Slot(str, str, str)
    def on_status_changed(self, job_id: str, old_status: str, new_status: str):
        """Job 상태 변경 핸들러"""
        logger.info(f"Job {job_id} 상태: {old_status} → {new_status}")

        # UI에서 상태 업데이트 (active → RUNNING 등)
        for i in range(self.tree_widget.topLevelItemCount()):
            item = self.tree_widget.topLevelItem(i)
            item_job_id = item.data(0, Qt.UserRole + 1)

            if item_job_id == job_id:
                # Tractor 상태 → UI 상태 매핑
                ui_status = {
                    "active": "RUNNING",
                    "blocked": "QUEUED",
                    "done": "DONE",
                    "error": "FAILED",
                }.get(new_status, new_status.upper())

                item.setText(3, ui_status)

    def send_google_chat_notification(self, job_id: str, status: str):
        """Google Chat 알림 전송 (선택사항)"""
        import requests

        webhook_url = "YOUR_GOOGLE_CHAT_WEBHOOK_URL"

        message = {
            "text": f"✅ Tractor Job {job_id} {status}"
        }

        try:
            response = requests.post(webhook_url, json=message)
            if response.status_code == 200:
                logger.info("✓ Google Chat 알림 전송 완료")
            else:
                logger.warning(f"⚠ Google Chat 알림 실패: {response.status_code}")
        except Exception as e:
            logger.error(f"✗ Google Chat 알림 오류: {e}")
```

---

## 비교 및 권장사항

### Method 1 vs Method 2

| 항목 | Method 1 (Polling) | Method 2 (Cleanup Task) |
|-----|-------------------|------------------------|
| **실시간성** | ⭐⭐⭐⭐⭐ (5초마다 업데이트) | ⭐⭐⭐ (완료 시에만 알림) |
| **중간 상태** | ✅ 가능 (active, blocked 등) | ❌ 불가 |
| **서버 부하** | ⚠️ 폴링으로 인한 부하 | ✅ 최소 |
| **정확도** | ✅ 높음 | ⚠️ 실패 시 알림 안 올 수 있음 |
| **구현 복잡도** | ✅ 간단 (이미 구현됨) | ⚠️ 중간 (Task 추가 필요) |
| **UI 반응성** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |

### 권장사항

**단일 Job, 실시간 상태 필요 → Method 1 (Polling)**
- Converting Mode에서 "Tractor 변환" 버튼 클릭 시
- 사용자가 UI에서 진행 상태 확인 필요
- 상태 변경 (QUEUED → RUNNING → DONE) 표시

**대량 Job, 배치 작업 → Method 2 (Cleanup Task) + Webhook**
- 야간 배치 작업
- 수십~수백 개의 Job 동시 제출
- Google Chat으로 완료 알림만 받으면 됨

**하이브리드 접근 (권장)**
```python
# 1. Job 제출 직후 5분간만 Polling (실시간 피드백)
monitor = monitor_job_simple(job_id, ...)
monitor.start()

# 2. 5분 후에도 완료 안 되면 Polling 중지, Cleanup Task로 대기
QTimer.singleShot(300000, monitor.stop)  # 5분 = 300,000ms
```

---

## 추가 개선 사항

### 1. Job ID 추출 개선

현재 `submit_job()`에서 Job ID를 추출하는데, tractor-spool 출력 형식이 변경되면 실패할 수 있습니다.

**대안**: Tractor Python API로 직접 제출
```python
# TractorService.submit_job() 개선
def submit_job_with_api(self, alf_path: str) -> Optional[str]:
    """Tractor Python API로 직접 제출"""
    if not self.author:
        return None

    try:
        # Alf 파일 읽기
        with open(alf_path, 'r') as f:
            alf_content = f.read()

        # API로 제출
        job = self.author.Job()
        job.fromTcl(alf_content)
        job_id = job.spool()  # 직접 제출하고 Job ID 반환

        logger.info(f"✓ Job 제출 완료: {job_id}")
        return str(job_id)

    except Exception as e:
        logger.error(f"✗ Job 제출 실패: {e}")
        return None
```

### 2. 여러 Job 동시 모니터링

```python
class JobMonitorManager:
    """여러 Job을 동시에 모니터링"""

    def __init__(self):
        self.monitors = {}  # {job_id: monitor}

    def add_job(self, job_id: str, on_completed, on_failed):
        monitor = monitor_job_simple(job_id, on_completed, on_failed)
        monitor.start()
        self.monitors[job_id] = monitor

    def remove_job(self, job_id: str):
        if job_id in self.monitors:
            self.monitors[job_id].stop()
            self.monitors[job_id].wait()
            del self.monitors[job_id]

    def stop_all(self):
        for monitor in self.monitors.values():
            monitor.stop()
            monitor.wait()
        self.monitors.clear()
```

### 3. 영구 히스토리 저장

```python
# Job 완료 시 히스토리 저장
def on_job_completed(self, job_id: str, status: str):
    # ... UI 업데이트

    # 히스토리 저장
    history_manager.add_job_record({
        'job_id': job_id,
        'date': datetime.now().strftime("%Y-%m-%d"),
        'startTime': start_time,
        'endTime': datetime.now().strftime("%H:%M:%S"),
        'status': 'completed',
        'assets': asset_data
    })
```

---

## 요약

1. **즉시 사용 가능**: `TractorJobMonitor` (src/services/tractor_monitor.py)
2. **UI 통합**: `ConvertingTab.on_tractor_convert_clicked()` 참고
3. **실시간 피드백**: Method 1 (Polling) 권장
4. **배치 작업**: Method 2 (Cleanup Task) + Webhook

모든 코드는 이미 구현되어 있으므로, UI에서 바로 사용 가능합니다! 🚀
