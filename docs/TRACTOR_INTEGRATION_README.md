# Tractor 통합 완료 문서

## 📦 구현된 파일 목록

### 1. 서비스 레이어

| 파일 | 설명 | 상태 |
|------|------|------|
| `src/services/tractor_service.py` | Tractor Job 생성 및 제출 서비스 | ✅ 완료 |
| `src/services/tractor_monitor.py` | Tractor Job 상태 모니터링 (QThread) | ✅ 완료 |

### 2. Maya 스크립트

| 파일 | 설명 | 상태 |
|------|------|------|
| `script/scan_scene_paths.py` | Maya 씬 경로 스캔 모듈 | ✅ 완료 |
| `script/run_scan_scene.py` | Maya Standalone 실행 스크립트 (Tractor용) | ✅ 완료 |

### 3. 문서 및 예제

| 파일 | 설명 | 상태 |
|------|------|------|
| `docs/TRACTOR_JOB_MONITORING_GUIDE.md` | Job 모니터링 가이드 (2가지 방법 + UI 통합) | ✅ 완료 |
| `examples/test_tractor_integration.py` | 통합 테스트 스크립트 | ✅ 완료 |

---

## 🚀 빠른 시작

### 1. Tractor Job 생성 및 제출

```python
from src.services.tractor_service import TractorService

# Service 생성
tractor_service = TractorService(user="chulho", project="TPM2")

# Asset 데이터 구성
asset_data = [
    {
        'asset': 'bg001',
        'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb',
        'type': 'bg'
    }
]

# Job 제출
job_id = tractor_service.create_and_submit_copy_scan_job(
    asset_data=asset_data,
    priority=100
)

print(f"Job ID: {job_id}")
```

### 2. Job 모니터링

```python
from src.services.tractor_monitor import monitor_job_simple

def on_completed(job_id, status):
    print(f"✓ Job {job_id} 완료!")

def on_failed(job_id, error):
    print(f"✗ Job {job_id} 실패: {error}")

monitor = monitor_job_simple(
    job_id=job_id,
    on_completed=on_completed,
    on_failed=on_failed
)
monitor.start()
```

### 3. 테스트 실행

```bash
# 프로젝트 루트에서 실행
rez-env python-3.13 pyside6 -- python examples/test_tractor_integration.py
```

---

## 📋 Tractor Job 구조

### Job 계층 구조

```
Job: [TPM2] FTP Copy & Scene Scan (N assets)
├── Main Task: Process N assets
│   ├── Asset Task: bg001
│   │   └── Copy Task: Copy bg001
│   │       └── Scan Task: Scan bg001  ← Copy 완료 후 실행
│   ├── Asset Task: bg002
│   │   └── Copy Task: Copy bg002
│   │       └── Scan Task: Scan bg002
│   └── ...
```

### Copy Task 상세

```bash
# 1. 대상 디렉토리 생성
mkdir -p /show/TPM2/X_proxy/p46_tpmovie/master/bg

# 2. FTP 폴더 복사 (덮어쓰기)
cp -rf /show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg \
       /show/TPM2/X_proxy/p46_tpmovie/master/
```

### Scan Task 상세

```bash
# Maya Standalone로 씬 스캔 실행
/usr/autodesk/maya2025/bin/mayapy \
  /storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter/script/run_scan_scene.py \
  /show/TPM2/X_proxy/p46_tpmovie/master/bg/bg001.mb
```

**Scan 내용**:
- File nodes (textures)
- References
- V-Ray paths
- XGen descriptions
- Arnold textures
- Cache systems

**출력**:
- Windows 드라이브 경로 (X:/Y:/Z:) 개수
- Linux 경로 개수
- 경로 변환 필요 여부 판단

---

## 🔄 경로 변환 로직

### FTP → X_proxy 경로 변환

```python
# Input (FTP)
/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb
                                             ^^^^^^  ← 날짜 폴더 제거

# Output (X_proxy)
/show/TPM2/X_proxy/p46_tpmovie/master/bg/bg001.mb
                                ^^^^^^  ← master로 고정
```

### 변환 코드 (TractorService 내부)

```python
ftp_base = "/show/TPM2/management/data/ftp/X/p46_tpmovie"
x_proxy_base = "/show/TPM2/X_proxy/p46_tpmovie/master"

# 날짜 폴더 제거: 251103/bg/bg001.mb → bg/bg001.mb
relative_path = scene_path.replace(ftp_base, "").lstrip('/')
parts = relative_path.split('/')
if len(parts) >= 3:
    type_and_file = '/'.join(parts[1:])  # bg/bg001.mb

dest_path = os.path.join(x_proxy_base, type_and_file)
# /show/TPM2/X_proxy/p46_tpmovie/master/bg/bg001.mb
```

---

## 🎯 UI 통합 체크리스트

### Converting Mode "Tractor 변환" 버튼 구현

- [ ] 1. Tree Widget에서 선택된 아이템 가져오기
  ```python
  selected_items = self.tree_widget.selectedItems()
  ```

- [ ] 2. Asset 데이터 구성
  ```python
  asset_data = []
  for item in selected_items:
      asset_data.append({
          'asset': item.text(0),        # Asset 이름
          'scene_path': item.data(...), # Full path
          'type': item.text(1)          # bg, cam, ch, pr
      })
  ```

- [ ] 3. Tractor Job 제출
  ```python
  job_id = tractor_service.create_and_submit_copy_scan_job(asset_data, priority=100)
  ```

- [ ] 4. Job 모니터링 시작
  ```python
  monitor = monitor_job_simple(job_id, on_completed, on_failed)
  monitor.status_changed.connect(on_status_changed)
  monitor.start()
  ```

- [ ] 5. UI 상태 업데이트
  ```python
  # STATUS 컬럼 업데이트: QUEUED → RUNNING → DONE/FAILED
  item.setText(3, "QUEUED")
  item.setData(0, Qt.UserRole + 1, job_id)  # Job ID 저장
  ```

- [ ] 6. 완료 시 처리
  ```python
  def on_job_completed(job_id, status):
      # STATUS 컬럼 "DONE"으로 변경
      # LAST CONVERT 컬럼 현재 시간 입력
      # LATEST 컬럼 ✓ 표시
      # 히스토리 저장
  ```

---

## 🛠️ 주요 API

### TractorService

```python
class TractorService:
    def __init__(self, user: str = "chulho", project: str = "TPM2")

    def create_copy_and_scan_job(
        self,
        asset_data: List[Dict],
        priority: int = 100
    ) -> Optional[str]:
        """Alf 파일 생성

        Returns:
            Alf 파일 경로 또는 None
        """

    def submit_job(self, alf_path: str) -> Optional[str]:
        """Tractor Job 제출

        Returns:
            Job ID 또는 None
        """

    def create_and_submit_copy_scan_job(
        self,
        asset_data: List[Dict],
        priority: int = 100
    ) -> Optional[str]:
        """생성 + 제출 통합

        Returns:
            Job ID 또는 None
        """
```

### TractorJobMonitor

```python
class TractorJobMonitor(QThread):
    # Signals
    job_completed = Signal(str, str)              # (job_id, status)
    job_failed = Signal(str, str)                 # (job_id, error_msg)
    status_changed = Signal(str, str, str)        # (job_id, old, new)

    def __init__(
        self,
        job_id: str,
        engine_host: str = "192.168.10.11:80",
        poll_interval: int = 5
    )

    def run(self):
        """모니터링 시작 (QThread.start() 호출 시 실행)"""

    def stop(self):
        """모니터링 중지"""

# 헬퍼 함수
def monitor_job_simple(
    job_id: str,
    on_completed: Optional[Callable] = None,
    on_failed: Optional[Callable] = None,
    poll_interval: int = 5
) -> TractorJobMonitor:
    """간편 사용"""
```

---

## 📊 Tractor 상태 코드

| Tractor 상태 | UI 표시 | 설명 |
|-------------|---------|------|
| `active` | RUNNING | 현재 실행 중 |
| `blocked` | QUEUED | 대기 중 (의존성 또는 리소스 대기) |
| `done` | DONE | 성공 완료 |
| `completed` | DONE | 성공 완료 |
| `error` | FAILED | 실행 중 오류 발생 |
| `killed` | FAILED | 사용자가 중단 |
| `failed` | FAILED | 실패 |
| `ready` | QUEUED | 실행 준비 완료 |

---

## 🔍 디버깅 팁

### Alf 파일 확인

```bash
# Alf 파일 위치
ls -lh /show/TPM2/tmp/alfscript/ftp_copy_scan_TPM2.alf

# 내용 확인
cat /show/TPM2/tmp/alfscript/ftp_copy_scan_TPM2.alf
```

### Tractor Engine 연결 테스트

```bash
# tractor-spool 테스트
unset PYTHONHOME && unset PYTHONPATH && \
/core/Linux/APPZ/renderFam/tractor/pixar/Tractor-2.2/bin/tractor-spool \
  --engine="192.168.10.11:80" \
  --user="chulho" \
  /show/TPM2/tmp/alfscript/ftp_copy_scan_TPM2.alf
```

### Maya Standalone 테스트

```bash
# run_scan_scene.py 직접 실행
/usr/autodesk/maya2025/bin/mayapy \
  /storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter/script/run_scan_scene.py \
  /show/TPM2/X_proxy/p46_tpmovie/master/bg/bg001.mb
```

### Job 상태 확인 (Python)

```python
import sys
sys.path.append("/core/Linux/APPZ/renderFam/tractor/pixar/tractor_python3")

import tractor.api.query as query

jobs = query.jobs(
    hostnames=["192.168.10.11"],
    port=80,
    jid="12345"  # Job ID
)

if jobs:
    job_info = jobs[0]
    print(f"State: {job_info.get('state')}")
    print(f"Title: {job_info.get('title')}")
```

---

## 📚 추가 문서

- **상세 가이드**: [TRACTOR_JOB_MONITORING_GUIDE.md](./TRACTOR_JOB_MONITORING_GUIDE.md)
- **Tractor Skill**: `~/.claude/skills/tractor/SKILL.md`
- **Tractor 샘플**: `~/.claude/skills/tractor/samples/`

---

## ✅ 완료 항목

- [x] TractorService 구현 (Alf 생성, Job 제출)
- [x] TractorJobMonitor 구현 (상태 폴링, Signal 기반)
- [x] Maya Standalone 스캔 스크립트
- [x] 경로 변환 로직 (FTP → X_proxy)
- [x] Task 계층 구조 (Copy → Scan 순차 실행)
- [x] Job ID 추출 및 반환
- [x] 통합 테스트 스크립트
- [x] 문서화

## 🔜 다음 단계

- [ ] UI에 "Tractor 변환" 버튼 연결
- [ ] Tree Widget 데이터 구조 정의
- [ ] STATUS 컬럼 실시간 업데이트
- [ ] 히스토리 저장 연동
- [ ] Google Chat 알림 (선택사항)
- [ ] 통합 테스트

---

**모든 백엔드 로직이 준비되었습니다!** 🎉
이제 UI에서 `TractorService`와 `TractorJobMonitor`를 호출하기만 하면 됩니다.
