# Shotgun 통합 가이드

## 🎯 개요

**Shotgun을 Single Source of Truth로 사용**하여 Asset 상태를 중앙 관리합니다.

```
Tool 시작 시: Shotgun → Tool (데이터 로드)
Job 완료 시: Tool → Shotgun (상태 업데이트)
```

---

## 🏗️ 전체 아키텍처

```
┌────────────────────────────────────────────────────────────────┐
│  Shotgun Database                                              │
│                                                                │
│  Asset Entity:                                                 │
│    - code: "bg001"                                             │
│    - sg_asset_type: "bg"                                       │
│    - sg_convert_status: "cmp" (wtg, ip, cmp, hld)             │
│    - sg_tractor_job_id: "12345"                                │
│    - sg_last_convert_date: "2025-11-19 15:00:00"              │
│    - sg_convert_error: "에러 메시지"                           │
└────────────────────────────────────────────────────────────────┘
         ▲                                   │
         │ 2. 상태 업데이트                   │ 1. 데이터 로드
         │                                   ▼
┌────────────────────────────────────────────────────────────────┐
│  Maya Converter Tool                                           │
│                                                                │
│  ┌──────────────────────────────────────────────────────┐    │
│  │ Tool 시작 시:                                        │    │
│  │  1. Shotgun에서 Asset 목록 로드                      │    │
│  │  2. 상태 확인 (완료 여부, 마지막 변환 시간)           │    │
│  │  3. UI 테이블에 표시                                 │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                                │
│  ┌──────────────────────────────────────────────────────┐    │
│  │ Tractor Job 제출:                                    │    │
│  │  1. Shotgun 상태 → "ip" (In Progress)               │    │
│  │  2. Tractor Job 제출                                 │    │
│  │  3. Job ID 저장                                      │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                                │
│  ┌──────────────────────────────────────────────────────┐    │
│  │ Webhook 알림 수신 시:                                │    │
│  │  1. Shotgun 상태 → "cmp" (Completed)                │    │
│  │  2. 마지막 변환 시간 업데이트                         │    │
│  │  3. UI 업데이트                                      │    │
│  └──────────────────────────────────────────────────────┘    │
└────────────────────────────────────────────────────────────────┘
```

---

## 📋 Shotgun Custom Fields 설정

### Asset Entity에 추가할 필드들

| Field Name | Type | 설명 | 값 예시 |
|-----------|------|------|--------|
| `sg_convert_status` | **Status List** | 변환 상태 | wtg, ip, cmp, hld |
| `sg_tractor_job_id` | **Text** | Tractor Job ID | "12345" |
| `sg_last_convert_date` | **Date & Time** | 마지막 변환 시간 | 2025-11-19 15:00:00 |
| `sg_convert_error` | **Text** | 에러 메시지 (실패 시) | "File not found" |
| `sg_scene_path` | **Text** | 씬 파일 경로 | /show/TPM2/... |

### Status List 값 정의

| 상태 코드 | 이름 | 의미 | 색상 |
|----------|------|------|------|
| `wtg` | Waiting | 대기 중 (아직 변환 안 함) | Grey |
| `ip` | In Progress | 변환 진행 중 (Tractor Job 실행 중) | Yellow |
| `cmp` | Completed | 변환 완료 | Green |
| `hld` | Hold | 실패/보류 | Red |

---

## 💻 구현 코드

### 1. Tool 시작 시 - Shotgun에서 Asset 로드

```python
# src/ui/converting_tab.py

from src.services.shotgun_service import ShotgunService

class ConvertingTab(QWidget):
    def __init__(self):
        super().__init__()

        # Shotgun Service 초기화
        self.sg_service = ShotgunService()
        self.sg_service.login()

        # 프로젝트 정보
        projects = self.sg_service.list_projects(
            filters=[["name", "is", "TPM2"]]
        )
        self.project = projects[0] if projects else None

        # UI 구성
        self.setup_ui()

        # Asset 로드
        self.load_assets_from_shotgun()

    def load_assets_from_shotgun(self):
        """Shotgun에서 Asset 목록 로드"""
        if not self.project:
            logger.error("프로젝트를 찾을 수 없습니다.")
            return

        # Asset 조회
        assets = self.sg_service.list_assets(
            project=self.project,
            fields=[
                "id",
                "code",
                "sg_asset_type",
                "sg_convert_status",
                "sg_tractor_job_id",
                "sg_last_convert_date",
                "sg_scene_path"
            ]
        )

        logger.info(f"✓ Shotgun에서 {len(assets)}개 Asset 로드")

        # UI 테이블에 추가
        for asset in assets:
            self.add_asset_to_table(asset)

    def add_asset_to_table(self, asset: dict):
        """Asset을 테이블에 추가"""
        row = self.table.rowCount()
        self.table.insertRow(row)

        # Asset 정보
        asset_id = asset['id']
        asset_code = asset['code']
        asset_type = asset.get('sg_asset_type', '')
        status = asset.get('sg_convert_status', 'wtg')
        last_convert = asset.get('sg_last_convert_date', '')
        scene_path = asset.get('sg_scene_path', '')

        # 테이블 셀 채우기
        self.table.setItem(row, 0, QTableWidgetItem(asset_code))
        self.table.setItem(row, 1, QTableWidgetItem(asset_type))
        self.table.setItem(row, 2, QTableWidgetItem(status))
        self.table.setItem(row, 3, QTableWidgetItem(str(last_convert)))
        self.table.setItem(row, 4, QTableWidgetItem(scene_path))

        # Asset ID 저장 (나중에 업데이트 시 사용)
        self.table.item(row, 0).setData(Qt.UserRole, asset_id)
```

---

### 2. Tractor Job 제출 시 - Shotgun 상태 업데이트 (In Progress)

```python
def on_tractor_convert_clicked(self):
    """Tractor 변환 버튼 클릭"""
    # 1. 선택된 Asset 가져오기
    selected_rows = self.table.selectionModel().selectedRows()

    asset_data = []
    asset_ids = []

    for row_index in selected_rows:
        row = row_index.row()

        # Asset 정보
        asset_code = self.table.item(row, 0).text()
        asset_id = self.table.item(row, 0).data(Qt.UserRole)
        scene_path = self.table.item(row, 4).text()
        asset_type = self.table.item(row, 1).text()

        asset_data.append({
            'asset': asset_code,
            'scene_path': scene_path,
            'type': asset_type
        })

        asset_ids.append(asset_id)

    # 2. Shotgun 상태 → "ip" (In Progress)
    for asset_id in asset_ids:
        self.sg_service.update_asset_convert_status(
            asset_id=asset_id,
            status="ip"  # In Progress
        )

    # 3. Tractor Job 제출
    job_id = self.tractor_service.create_and_submit_copy_scan_job(
        asset_data=asset_data,
        webhook_url=self.webhook_url
    )

    if job_id:
        # 4. Job ID를 Shotgun에 저장
        for asset_id in asset_ids:
            self.sg_service.update_asset_convert_status(
                asset_id=asset_id,
                status="ip",
                job_id=job_id
            )

        logger.info(f"✓ Job {job_id} 제출 완료")

        # 5. UI 업데이트
        for row_index in selected_rows:
            row = row_index.row()
            self.table.item(row, 2).setText("ip")  # STATUS 컬럼
```

---

### 3. Webhook 알림 수신 시 - Shotgun 상태 업데이트 (Completed)

```python
def handle_job_completed(self, job_id: str, status: str, data: dict):
    """Webhook 알림 수신 → Shotgun 업데이트"""
    logger.info(f"✓ Job {job_id} 완료!")

    # 1. 완료된 Asset 목록
    asset_codes = data.get('assets', [])

    # 2. Shotgun Asset ID 찾기
    asset_updates = []

    for asset_code in asset_codes:
        # Shotgun에서 Asset 찾기
        asset = self.sg_service.find_asset_by_code(
            asset_code=asset_code,
            project=self.project
        )

        if asset:
            asset_updates.append({
                'asset_id': asset['id'],
                'status': 'cmp',  # Completed
                'job_id': job_id
            })

    # 3. Shotgun Batch 업데이트
    if asset_updates:
        self.sg_service.batch_update_convert_status(asset_updates)
        logger.info(f"✓ Shotgun 업데이트: {len(asset_updates)}개 Asset → cmp")

    # 4. UI 업데이트
    for i in range(self.table.rowCount()):
        asset_code = self.table.item(i, 0).text()

        if asset_code in asset_codes:
            self.table.item(i, 2).setText("cmp")  # STATUS
            self.table.item(i, 3).setText(data.get('timestamp', ''))  # LAST CONVERT
```

---

### 4. Job 실패 시 - Shotgun 상태 업데이트 (Hold)

```python
def handle_job_failed(self, job_id: str, error_msg: str, data: dict):
    """Job 실패 처리"""
    logger.error(f"✗ Job {job_id} 실패: {error_msg}")

    # 1. 실패한 Asset 목록
    asset_codes = data.get('assets', [])

    # 2. Shotgun 업데이트
    for asset_code in asset_codes:
        asset = self.sg_service.find_asset_by_code(
            asset_code=asset_code,
            project=self.project
        )

        if asset:
            self.sg_service.update_asset_convert_status(
                asset_id=asset['id'],
                status='hld',  # Hold
                job_id=job_id,
                error_message=error_msg
            )

    # 3. UI 업데이트
    for i in range(self.table.rowCount()):
        asset_code = self.table.item(i, 0).text()

        if asset_code in asset_codes:
            self.table.item(i, 2).setText("hld")  # STATUS
```

---

## 🔄 전체 워크플로우

### A. Tool 시작 시

```python
# 1. Shotgun 로그인
sg_service = ShotgunService()
sg_service.login()

# 2. 프로젝트 찾기
projects = sg_service.list_projects(filters=[["name", "is", "TPM2"]])
project = projects[0]

# 3. Asset 로드
assets = sg_service.list_assets(
    project=project,
    fields=[
        "id", "code", "sg_asset_type",
        "sg_convert_status", "sg_last_convert_date"
    ]
)

# 4. UI 테이블에 표시
for asset in assets:
    add_to_table(asset)
```

### B. Tractor Job 제출

```python
# 1. 선택된 Asset 수집
asset_data = get_selected_assets()
asset_ids = get_selected_asset_ids()

# 2. Shotgun 상태 → "ip"
for asset_id in asset_ids:
    sg_service.update_asset_convert_status(asset_id, "ip")

# 3. Tractor Job 제출
job_id = tractor_service.create_and_submit_copy_scan_job(
    asset_data=asset_data,
    webhook_url=webhook_url
)

# 4. Job ID 저장
for asset_id in asset_ids:
    sg_service.update_asset_convert_status(asset_id, "ip", job_id=job_id)
```

### C. Webhook 알림 수신

```python
# 1. Asset 목록 추출
asset_codes = data['assets']

# 2. Shotgun Asset ID 매핑
asset_updates = []
for asset_code in asset_codes:
    asset = sg_service.find_asset_by_code(asset_code, project)
    asset_updates.append({
        'asset_id': asset['id'],
        'status': 'cmp',
        'job_id': job_id
    })

# 3. Batch 업데이트
sg_service.batch_update_convert_status(asset_updates)

# 4. UI 업데이트
update_ui_status(asset_codes, "cmp")
```

---

## 📊 Shotgun Query 예제

### Asset 목록 조회 (변환 필요한 것만)

```python
# 상태가 "wtg" (Waiting)인 Asset만 조회
assets = sg_service.list_assets(
    project=project,
    filters=[
        ["sg_convert_status", "is", "wtg"]
    ],
    fields=[
        "id", "code", "sg_asset_type",
        "sg_scene_path", "sg_convert_status"
    ]
)
```

### 최근 변환된 Asset 조회

```python
# 오늘 변환된 Asset
from datetime import datetime, timedelta

today = datetime.now().date()
assets = sg_service.list_assets(
    project=project,
    filters=[
        ["sg_last_convert_date", "greater_than", today]
    ]
)
```

### 특정 Job ID로 Asset 찾기

```python
assets = sg_service.list_assets(
    project=project,
    filters=[
        ["sg_tractor_job_id", "is", "12345"]
    ]
)
```

---

## 🎯 장점

### ✅ Single Source of Truth
- 모든 상태 정보가 Shotgun에 중앙 관리됨
- Tool을 껐다 켜도 상태 유지
- 여러 사용자가 동시 작업 가능

### ✅ 히스토리 추적
- Shotgun Activity Stream으로 변경 이력 자동 기록
- 누가 언제 변환했는지 추적 가능

### ✅ 통합 파이프라인
- 다른 툴(Nuke, Houdini 등)에서도 Shotgun 데이터 활용
- 아티스트들이 Shotgun Web UI에서도 상태 확인 가능

### ✅ 리포팅
- Shotgun Dashboard로 통계 확인
- "오늘 변환된 Asset 개수", "실패율" 등

---

## 🔧 환경변수 설정

```bash
# ~/.bashrc 또는 rez 환경

export SHOTGRID_SITE="your-studio"  # https://your-studio.shotgunstudio.com
export SHOTGRID_SCRIPT_NAME="maya_converter"
export SHOTGRID_SCRIPT_KEY="your-api-key-here"
```

---

## 📝 요약

| 단계 | 동작 | Shotgun 상태 |
|------|------|-------------|
| **Tool 시작** | Asset 목록 로드 | wtg → 테이블 표시 |
| **Job 제출** | 상태 업데이트 | wtg → ip |
| **Job 실행 중** | (Tractor에서 작업) | ip 유지 |
| **Job 완료** | Webhook 수신 → 상태 업데이트 | ip → cmp |
| **Job 실패** | Webhook 수신 → 에러 저장 | ip → hld |

**완벽한 통합 파이프라인!** 🎉

Shotgun이 모든 상태의 중심이 되어, Tool은 단순히 Shotgun의 View/Controller 역할만 수행합니다.
