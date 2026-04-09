# FTP → X_Proxy 파이프라인 세부 기술 계획서

## 🎯 목표
FTP 폴더의 에셋을 자동으로 검수하고 X_Proxy 서버로 퍼블리싱한 후 ShotGrid 상태를 업데이트하는 완전 자동화 파이프라인 구축

---

## 📝 Phase 1: FTP 데이터 수집 및 JSON 생성

### 1.1 FTP 폴더 구조 분석
```
/show/TPM2/X_proxy/p46_tpmovie/work/
├── 251103/           # YYMMDD 형식
│   ├── bg/
│   │   ├── bg001/
│   │   │   ├── maya/
│   │   │   │   └── bg001_v001.ma
│   │   │   └── textures/
│   │   └── bg002/
│   ├── ch/
│   └── pr/
├── 251106/
└── 251119/
```

### 1.2 스캔 프로세스 (기존 scan_ftp_assets.py 활용)
**실행 주기**: 1분 간격 (cron 또는 QTimer)

**스캔 대상**:
- 날짜 폴더: 최근 30일 이내만 스캔
- 에셋 타입: bg, ch, pr, cam
- 파일 형식: .ma, .mb (Maya 씬 파일)

### 1.3 JSON 데이터 구조
**파일 위치**: `/show/TPM2/X_proxy/p46_tpmovie/work/.asset_index.json`

```json
{
  "scan_timestamp": "2025-11-23T10:30:00",
  "scan_duration_ms": 1234,
  "total_assets": 45,
  "new_assets": 5,
  "modified_assets": 3,
  "assets_by_date": {
    "251119": {
      "bg": [
        {
          "name": "bg001",
          "scene_file": "maya/bg001_v001.ma",
          "file_size": 15678900,
          "modified_time": "2025-11-19T09:15:00",
          "texture_count": 23,
          "reference_count": 5,
          "status": "new",  // new, modified, unchanged
          "checksum": "md5:abc123def456",
          "maya_version": "2025"
        }
      ],
      "ch": [...],
      "pr": [...]
    }
  },
  "comparison": {
    "previous_scan": "2025-11-23T10:29:00",
    "added": ["bg001", "ch005"],
    "modified": ["pr003"],
    "removed": []
  }
}
```

### 1.4 변경 감지 로직
```
IF file_checksum != previous_checksum:
    status = "modified"
ELIF asset not in previous_scan:
    status = "new"
ELSE:
    status = "unchanged"
```

---

## 🔘 Phase 2: X_Proxy 버튼 구현

### 2.1 UI 위치 및 디자인
**위치**: `src/ui/components/action_buttons.py`

```
기존 버튼 레이아웃:
[파일 스캔] [Tractor 변환] [Priority: 100 ▼]

수정 후:
[파일 스캔] [Tractor 변환] [X_Proxy ✓] [Priority: 100 ▼]
```

**버튼 속성**:
- 색상: 보라색 그라데이션 (#8B5CF6 → #7C3AED)
- 아이콘: 체크마크 (✓)
- 툴팁: "선택된 에셋을 X_Proxy로 퍼블리싱"
- 활성화 조건: 1개 이상 에셋 선택 시

### 2.2 버튼 클릭 이벤트 처리
```
clicked 시그널 → validate_selection() → prepare_validation_data() → submit_to_tractor()
```

### 2.3 선택 데이터 수집
```python
selected_assets = {
    "request_id": "xproxy_20251123_103000",
    "user": "chulho",
    "tool": "MayaDataConverter",
    "assets": [
        {
            "type": "bg",
            "name": "bg001",
            "source_path": "/show/TPM2/X_proxy/p46_tpmovie/work/251119/bg/bg001",
            "scene_file": "maya/bg001_v001.ma",
            "priority": 100
        }
    ]
}
```

---

## 🚀 Phase 3: 렌더팜 Maya 검수 시스템

### 3.1 Tractor Job 구조
```
Job: XPROXY_Validate_20251123_103000
├── Task: Setup_Environment
│   ├── Command: "rez-env maya-2025"
│   └── Command: "export MAYA_SCRIPT_PATH=/core/TD/maya_validators"
├── Task: Validate_Assets [foreach asset]
│   ├── Subtask: bg001_validation
│   │   ├── Command: "mayapy /tmp/validate_xproxy.py --asset bg001 --path /show/..."
│   │   └── Command: "echo VALIDATION_COMPLETE"
│   ├── Subtask: ch005_validation
│   └── Subtask: pr003_validation
└── Task: Collect_Results
    ├── Command: "python /tmp/collect_validation_results.py"
    └── Command: "curl -X POST http://192.168.10.7:8002/tractor-message ..."
```

### 3.2 Maya 검수 스크립트 (/tmp/validate_xproxy.py)
**검수 항목**:

1. **씬 파일 무결성**
   - 파일 오픈 가능 여부
   - Maya 버전 호환성
   - 씬 파일 손상 체크

2. **텍스처 경로 검증**
   ```python
   # 체크 로직
   for texture_node in cmds.ls(type='file'):
       path = cmds.getAttr(f"{texture_node}.fileTextureName")
       if not os.path.exists(path):
           errors.append(f"Missing texture: {path}")
   ```

3. **레퍼런스 파일 검증**
   - 모든 레퍼런스 경로 존재 확인
   - 레퍼런스 네임스페이스 충돌 체크
   - 순환 레퍼런스 감지

4. **렌더 설정 검증**
   - V-Ray/Arnold 플러그인 로드 상태
   - 렌더 레이어 설정
   - AOV 설정 확인

5. **XGen 검증** (있는 경우)
   - Description 파일 경로
   - Archive 파일 존재
   - Palette 경로 유효성

### 3.3 검수 결과 JSON
**파일 위치**: `/tmp/xproxy_validation_[request_id].json`

```json
{
  "request_id": "xproxy_20251123_103000",
  "job_id": "tractor_567890",
  "validation_timestamp": "2025-11-23T10:35:00",
  "total_assets": 3,
  "passed": 2,
  "failed": 1,
  "details": [
    {
      "asset": "bg001",
      "type": "bg",
      "status": "PASS",
      "checks": {
        "scene_integrity": "PASS",
        "texture_paths": "PASS (23/23 valid)",
        "references": "PASS (5/5 valid)",
        "render_settings": "PASS",
        "xgen": "N/A"
      },
      "warnings": [],
      "validation_time_ms": 3456
    },
    {
      "asset": "ch005",
      "type": "ch",
      "status": "FAIL",
      "checks": {
        "scene_integrity": "PASS",
        "texture_paths": "FAIL (18/20 valid)",
        "references": "PASS (3/3 valid)",
        "render_settings": "PASS",
        "xgen": "FAIL"
      },
      "errors": [
        "Missing texture: /show/TPM2/textures/ch005_diff.exr",
        "Missing texture: /show/TPM2/textures/ch005_spec.exr",
        "XGen archive not found: /show/TPM2/xgen/ch005_hair.xarc"
      ],
      "warnings": [
        "Texture using absolute path instead of relative"
      ],
      "validation_time_ms": 5678
    }
  ],
  "summary": {
    "can_proceed": true,  // true if at least 1 asset passed
    "proceed_list": ["bg001", "pr003"],
    "blocked_list": ["ch005"],
    "total_validation_time_ms": 15234
  }
}
```

---

## 📡 Phase 4: 툴 알림 시스템

### 4.1 Tractor 완료 후 Webhook 전송
**Tractor Job 마지막 Command**:
```bash
curl -X POST http://192.168.10.7:8002/tractor-message \
  -H "Content-Type: application/json" \
  -d '{
    "type": "xproxy_validation_complete",
    "request_id": "xproxy_20251123_103000",
    "job_id": "tractor_567890",
    "status": "completed",
    "passed_count": 2,
    "failed_count": 1,
    "validation_result": "/tmp/xproxy_validation_xproxy_20251123_103000.json",
    "submitted_by": "chulho",
    "tool_name": "MayaDataConverter"
  }'
```

### 4.2 WebSocket 브로드캐스트
**Webhook Server (192.168.10.7:8002)**:
```python
# webhook_broadcast.py
@app.post("/tractor-message")
async def tractor_message(request: Request):
    body = await request.json()

    if body.get("type") == "xproxy_validation_complete":
        # 검수 결과 JSON 읽기
        result_file = body.get("validation_result")
        with open(result_file, 'r') as f:
            validation_data = json.load(f)

        # 브로드캐스트 메시지 구성
        message = {
            "type": "xproxy_validation_complete",
            "request_id": body.get("request_id"),
            "validation_data": validation_data,
            "timestamp": datetime.now().isoformat()
        }

        await broadcast_message(message)
```

### 4.3 툴에서 알림 수신
**WebSocket Client (websocket_client.py)**:
```python
# 새로운 시그널 추가
xproxy_validation_complete = Signal(str, dict)  # request_id, validation_data

# 메시지 처리
elif msg_type == "xproxy_validation_complete":
    request_id = data.get("request_id")
    validation_data = data.get("validation_data")

    # UI 업데이트를 위한 시그널 발생
    self.xproxy_validation_complete.emit(request_id, validation_data)
```

### 4.4 UI 알림 표시
```python
# main_window.py
def on_xproxy_validation_complete(self, request_id, validation_data):
    # 1. 토스트 알림 표시
    self.show_toast(
        f"✓ X_Proxy 검수 완료: "
        f"{validation_data['passed']}개 통과, "
        f"{validation_data['failed']}개 실패"
    )

    # 2. 테이블 상태 업데이트
    for asset in validation_data['details']:
        self.update_asset_status(asset['asset'], asset['status'])

    # 3. 통과한 에셋만 다음 단계 진행
    if validation_data['summary']['can_proceed']:
        self.proceed_to_xproxy_publish(validation_data['summary']['proceed_list'])
```

---

## 💾 Phase 5: X_Proxy 서버 파일 저장

### 5.1 퍼블리싱 대상 결정
```python
# 검수 통과한 에셋만 선별
publish_list = [
    asset for asset in validation_data['details']
    if asset['status'] == 'PASS'
]
```

### 5.2 파일 복사 구조
**소스**: `/show/TPM2/X_proxy/p46_tpmovie/work/[date]/[type]/[asset]/`
**대상**: `/show/TPM2/X_proxy/p46_tpmovie/master/[type]/[asset]/`

### 5.3 버전 관리 시스템
```python
# 버전 확인 및 증가
def get_next_version(master_path, asset_name):
    existing_versions = glob.glob(f"{master_path}/{asset_name}_v*.ma")
    if not existing_versions:
        return "v001"

    versions = [int(v.split('_v')[1].split('.')[0]) for v in existing_versions]
    return f"v{max(versions) + 1:03d}"
```

### 5.4 퍼블리싱 프로세스
```python
def publish_to_xproxy(asset_data):
    source_dir = asset_data['source_path']
    asset_type = asset_data['type']
    asset_name = asset_data['name']

    # 1. 대상 디렉토리 생성
    master_dir = f"/show/TPM2/X_proxy/p46_tpmovie/master/{asset_type}/{asset_name}"
    os.makedirs(f"{master_dir}/maya", exist_ok=True)
    os.makedirs(f"{master_dir}/textures", exist_ok=True)

    # 2. Maya 파일 복사 (버전 관리)
    next_version = get_next_version(f"{master_dir}/maya", asset_name)
    shutil.copy2(
        f"{source_dir}/maya/{asset_name}_v001.ma",
        f"{master_dir}/maya/{asset_name}_{next_version}.ma"
    )

    # 3. 텍스처 파일 복사
    for texture in glob.glob(f"{source_dir}/textures/*"):
        shutil.copy2(texture, f"{master_dir}/textures/")

    # 4. 메타데이터 생성
    metadata = {
        "published_at": datetime.now().isoformat(),
        "published_by": "chulho",
        "source_path": source_dir,
        "version": next_version,
        "validation_result": "PASS"
    }

    with open(f"{master_dir}/.metadata.json", 'w') as f:
        json.dump(metadata, f, indent=2)

    return {
        "asset": asset_name,
        "published_path": master_dir,
        "version": next_version,
        "status": "success"
    }
```

### 5.5 퍼블리싱 결과 JSON
```json
{
  "request_id": "xproxy_20251123_103000",
  "publish_timestamp": "2025-11-23T10:40:00",
  "total_published": 2,
  "results": [
    {
      "asset": "bg001",
      "type": "bg",
      "published_path": "/show/TPM2/X_proxy/p46_tpmovie/master/bg/bg001",
      "version": "v002",
      "files_copied": {
        "maya": 1,
        "textures": 23
      },
      "status": "success"
    },
    {
      "asset": "pr003",
      "type": "pr",
      "published_path": "/show/TPM2/X_proxy/p46_tpmovie/master/pr/pr003",
      "version": "v001",
      "files_copied": {
        "maya": 1,
        "textures": 8
      },
      "status": "success"
    }
  ]
}
```

---

## 📊 Phase 6: ShotGrid 상태 업데이트

### 6.1 ShotGrid 연결 설정
```python
# shotgun_service.py
from shotgun_api3 import Shotgun

sg = Shotgun(
    base_url="https://m83.shotgrid.autodesk.com",
    script_name="maya_data_converter",
    api_key="[API_KEY]"
)
```

### 6.2 에셋 매칭 로직
```python
def find_shotgrid_asset(asset_name):
    # SceneDescription 필드로 매칭
    filters = [
        ["project", "is", {"type": "Project", "id": 217}],  # TPM2
        ["sg_asset_scene_description", "contains", asset_name]
    ]

    fields = ["id", "code", "sg_status_list", "sg_asset_scene_description"]

    assets = sg.find("Asset", filters, fields)

    if assets:
        return assets[0]  # 첫 번째 매칭 반환

    # SceneDescription 없으면 이름으로 매칭 시도
    filters[1] = ["code", "is", asset_name]
    assets = sg.find("Asset", filters, fields)

    return assets[0] if assets else None
```

### 6.3 상태 업데이트 매핑
```python
STATUS_MAPPING = {
    "validation_pending": "wtg",     # Waiting to Start
    "validation_running": "ip",       # In Progress
    "validation_failed": "hld",       # On Hold
    "published_to_xproxy": "fin",     # Final
}

def update_shotgrid_status(asset_name, new_status):
    asset = find_shotgrid_asset(asset_name)

    if not asset:
        logger.warning(f"ShotGrid asset not found: {asset_name}")
        return False

    # 이전 상태 기록
    old_status = asset.get("sg_status_list")

    # 상태 업데이트
    sg.update(
        "Asset",
        asset["id"],
        {"sg_status_list": STATUS_MAPPING[new_status]}
    )

    # 이력 기록
    log_status_change(asset_name, old_status, new_status)

    # Webhook 알림 전송
    notify_status_change(asset, old_status, new_status)

    return True
```

### 6.4 상태 변경 알림
```python
def notify_status_change(asset, old_status, new_status):
    # ShotGrid 상태 변경 webhook 전송
    webhook_data = {
        "entity_type": "Asset",
        "entity_id": asset["id"],
        "entity_name": asset["code"],
        "field_name": "sg_status_list",
        "old_value": old_status,
        "new_value": STATUS_MAPPING[new_status],
        "user": "chulho",
        "timestamp": datetime.now().isoformat(),
        "project": {"id": 217, "name": "TPM2"}
    }

    requests.post(
        "http://192.168.10.7:8002/webhook/shotgun-status",
        json=webhook_data
    )
```

### 6.5 이력 관리
```json
// ~/.mayaDataConverter/xproxy_history/2025-11.json
{
  "month": "2025-11",
  "xproxy_publishes": [
    {
      "request_id": "xproxy_20251123_103000",
      "date": "2025-11-23",
      "time": "10:40:00",
      "user": "chulho",
      "assets_validated": 3,
      "assets_passed": 2,
      "assets_published": 2,
      "shotgrid_updates": [
        {
          "asset": "bg001",
          "entity_id": 12345,
          "old_status": "wtg",
          "new_status": "fin",
          "timestamp": "2025-11-23T10:41:00"
        }
      ],
      "total_duration_ms": 360000
    }
  ]
}
```

---

## 🔄 Phase 7: 전체 워크플로우 통합

### 7.1 시퀀스 다이어그램
```
사용자         툴           FTP스캐너      Tractor       Webhook      X_Proxy      ShotGrid
  │            │              │             │             │            │             │
  │            │◄─────────────┤             │             │            │             │
  │            │   JSON 생성  │             │             │            │             │
  │            │              │             │             │            │             │
  ├──클릭──────►│              │             │             │            │             │
  │ X_Proxy    │              │             │             │            │             │
  │            ├──────────────┼─────────────►             │            │             │
  │            │              │   Job 생성  │             │            │             │
  │            │              │             ├─────────────►│            │             │
  │            │              │             │ 검수 완료   │            │             │
  │            │◄─────────────┼─────────────┼─────────────┤            │             │
  │            │          WebSocket 알림                  │            │             │
  │            ├──────────────┼─────────────┼─────────────┼────────────►│             │
  │            │              │             │             │  파일 복사  │             │
  │            ├──────────────┼─────────────┼─────────────┼────────────┼─────────────►│
  │            │              │             │             │            │ 상태 업데이트│
  │◄───────────┤              │             │             │            │             │
  │  완료 알림  │              │             │             │            │             │
```

### 7.2 에러 처리 매트릭스

| 단계 | 에러 타입 | 처리 방법 | 롤백 여부 |
|------|-----------|-----------|-----------|
| FTP 스캔 | 파일 접근 실패 | 로그 기록, 다음 스캔 시 재시도 | No |
| 검수 | Maya 오픈 실패 | 에셋 상태를 'error'로 표시 | No |
| 검수 | 텍스처 누락 | 경고 표시, 사용자 확인 필요 | No |
| 퍼블리싱 | 디스크 공간 부족 | 작업 중단, 관리자 알림 | Yes |
| 퍼블리싱 | 파일 복사 실패 | 3회 재시도 후 실패 처리 | Yes |
| ShotGrid | API 연결 실패 | 큐에 저장, 나중에 재시도 | No |
| ShotGrid | 에셋 매칭 실패 | 로그 기록, 수동 처리 필요 | No |

### 7.3 성능 최적화
1. **병렬 처리**
   - 에셋별 검수를 병렬로 실행 (최대 5개 동시)
   - Tractor Blade 할당 최적화

2. **캐싱**
   - FTP 스캔 결과 1분간 캐시
   - ShotGrid 에셋 정보 5분간 캐시

3. **배치 처리**
   - 여러 에셋을 하나의 Job으로 묶어 처리
   - ShotGrid API 호출 최소화 (batch update)

### 7.4 모니터링 대시보드
```python
# 실시간 상태 표시
dashboard_data = {
    "ftp_scan": {
        "last_scan": "2025-11-23T10:30:00",
        "new_assets": 5,
        "next_scan": "2025-11-23T10:31:00"
    },
    "validation_queue": {
        "pending": 3,
        "running": 2,
        "completed_today": 45
    },
    "xproxy_publish": {
        "today_published": 42,
        "total_size_gb": 125.3,
        "average_time_min": 3.5
    },
    "shotgrid_sync": {
        "last_sync": "2025-11-23T10:40:00",
        "updates_pending": 0,
        "sync_errors": 0
    }
}
```

---

## 🛠️ 구현 체크리스트

### Week 1: 기본 인프라
- [ ] FTP 스캐너 스케줄러 설정 (cron/QTimer)
- [ ] JSON 스키마 정의 및 검증
- [ ] X_Proxy 버튼 UI 추가
- [ ] 버튼 이벤트 핸들러 구현
- [ ] 선택 데이터 수집 로직

### Week 2: 검수 시스템
- [ ] Maya 검수 스크립트 작성
- [ ] Tractor Job 템플릿 생성
- [ ] Job 제출 API 구현
- [ ] 검수 결과 파서
- [ ] WebSocket 알림 통합

### Week 3: 퍼블리싱 및 동기화
- [ ] X_Proxy 파일 복사 로직
- [ ] 버전 관리 시스템
- [ ] 메타데이터 생성
- [ ] ShotGrid API 통합
- [ ] 상태 업데이트 로직
- [ ] 에러 처리 및 재시도

### Week 4: 최적화 및 테스트
- [ ] 병렬 처리 구현
- [ ] 캐싱 시스템
- [ ] 모니터링 대시보드
- [ ] 통합 테스트
- [ ] 문서화

---

## 📚 기술 참조

### API 엔드포인트
- FTP 스캔 결과: `GET /api/ftp/scan-results`
- 검수 요청: `POST /api/validation/submit`
- 검수 상태: `GET /api/validation/status/{request_id}`
- 퍼블리싱 요청: `POST /api/xproxy/publish`
- ShotGrid 동기화: `POST /api/shotgrid/sync`

### 환경 변수
```bash
export XPROXY_MASTER_PATH="/show/TPM2/X_proxy/p46_tpmovie/master"
export WEBHOOK_SERVER="http://192.168.10.7:8002"
export TRACTOR_ENGINE="tractor-engine.m83.com"
export SHOTGRID_SITE="https://m83.shotgrid.autodesk.com"
```

### 로그 레벨
- DEBUG: 모든 상세 정보
- INFO: 일반 작업 정보
- WARNING: 재시도 가능한 에러
- ERROR: 처리 불가능한 에러
- CRITICAL: 시스템 중단 필요

---

## 🚨 위험 요소 및 대응

1. **대용량 파일 처리**
   - 위험: 4GB 이상 Maya 파일
   - 대응: 스트리밍 복사, 청크 단위 처리

2. **네트워크 단절**
   - 위험: 퍼블리싱 중 연결 끊김
   - 대응: 체크섬 검증, 재개 가능한 복사

3. **Tractor 과부하**
   - 위험: 동시 Job 과다
   - 대응: 큐 제한, Priority 동적 조정

4. **ShotGrid API 제한**
   - 위험: Rate limit 초과
   - 대응: 요청 스로틀링, 배치 처리

5. **디스크 공간 부족**
   - 위험: X_Proxy 서버 용량 부족
   - 대응: 사전 용량 체크, 자동 정리