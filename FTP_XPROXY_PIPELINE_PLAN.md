# FTP → X_Proxy 파이프라인 계획서

## 📋 프로젝트 개요
FTP 폴더의 에셋을 검수하여 X_Proxy 서버로 퍼블리싱하고 ShotGrid 상태를 업데이트하는 자동화 파이프라인

## 🎯 목표
1. FTP 폴더의 신규 에셋 자동 감지
2. 렌더팜을 통한 Maya 씬 검수
3. 검수 통과 에셋의 X_Proxy 서버 퍼블리싱
4. ShotGrid 에셋 상태 자동 업데이트

---

## 📊 시스템 구성도

```
┌─────────────────┐     ┌──────────────┐     ┌─────────────┐
│   FTP Folder    │────▶│ JSON 생성기  │────▶│  X_Proxy    │
│ /show/TPM2/     │     │ (기존 스크립트)│     │   Button    │
└─────────────────┘     └──────────────┘     └─────────────┘
                                                     │
                                                     ▼
┌─────────────────┐     ┌──────────────┐     ┌─────────────┐
│   ShotGrid      │◀────│   Webhook    │◀────│  Tractor    │
│  Status Update  │     │   Broadcast  │     │ Render Farm │
└─────────────────┘     └──────────────┘     └─────────────┘
                                                     │
                                                     ▼
                        ┌──────────────┐     ┌─────────────┐
                        │ 검수 결과    │────▶│  X_Proxy    │
                        │    JSON      │     │   Server    │
                        └──────────────┘     └─────────────┘
```

---

## 🔄 워크플로우 단계

### 1단계: FTP 데이터 수집
**활용 도구**: 기존 스크립트
- `scan_ftp_assets.py` - FTP 에셋 스캔 및 JSON 생성
- `ftp_folder_monitor.py` - 폴더 모니터링
- `scan_xproxy_assets.py` - X_Proxy 에셋 스캔

**입력**: FTP 폴더 경로
- `/show/TPM2/X_proxy/p46_tpmovie/work/[날짜폴더]`

**출력**: `.asset_index.json`
```json
{
  "timestamp": "2025-11-23T10:00:00",
  "total_assets": 50,
  "assets": {
    "bg": [...],
    "ch": [...],
    "pr": [...]
  }
}
```

### 2단계: X_Proxy 버튼 트리거
**UI 컴포넌트**: MayaDataConverter 툴
- 새로운 X_Proxy 버튼 추가 위치: 액션 버튼 영역
- 버튼 동작: 선택된 에셋들을 검수 큐에 추가

**프로세스**:
1. 사용자가 테이블에서 에셋 선택
2. X_Proxy 버튼 클릭
3. 검수 Job 생성 요청

### 3단계: 렌더팜 Maya 검수
**Tractor 스킬 활용**:
- Job 타입: Maya 씬 검증
- Command: `mayapy` 스탠드얼론 실행
- 검수 항목:
  - 텍스처 경로 유효성
  - 레퍼런스 파일 존재 여부
  - V-Ray/Arnold 설정 체크
  - XGen 경로 검증

**Job 구조**:
```
Job: X_Proxy_Validation_[날짜]_[시간]
├── Task: Asset_Validation
│   ├── Command: Maya 씬 오픈
│   ├── Command: 텍스처 경로 체크
│   ├── Command: 레퍼런스 체크
│   └── Command: 결과 JSON 생성
└── Cleanup: 임시 파일 정리
```

### 4단계: 검수 결과 처리
**출력 형식**: 검수 결과 JSON
```json
{
  "job_id": "tractor_12345",
  "timestamp": "2025-11-23T11:00:00",
  "results": [
    {
      "asset": "bg001",
      "status": "pass",
      "checks": {
        "texture_paths": "valid",
        "references": "valid",
        "render_settings": "valid"
      }
    },
    {
      "asset": "ch002",
      "status": "fail",
      "checks": {
        "texture_paths": "invalid",
        "errors": ["missing: /path/texture.exr"]
      }
    }
  ]
}
```

### 5단계: WebSocket 알림
**Webhook Broadcast Server** (포트 8002):
- 엔드포인트: `/tractor-message`
- 브로드캐스트: 모든 연결된 클라이언트
- 메시지 타입: `x_proxy_validation_complete`

**알림 데이터**:
```json
{
  "type": "x_proxy_validation_complete",
  "job_id": "tractor_12345",
  "passed_assets": ["bg001", "pr003"],
  "failed_assets": ["ch002"],
  "tool_name": "X_Proxy_Validator",
  "submitted_by": "chulho"
}
```

### 6단계: X_Proxy 서버 퍼블리싱
**대상 경로**: `/show/TPM2/X_proxy/p46_tpmovie/master/`

**파일 구조**:
```
master/
├── bg/
│   └── bg001/
│       ├── maya/
│       │   └── bg001_v001.ma
│       └── textures/
├── ch/
└── pr/
```

**퍼블리싱 규칙**:
- 검수 통과 에셋만 복사
- 버전 관리 적용
- 메타데이터 생성

### 7단계: ShotGrid 상태 업데이트
**ShotGrid API 활용**:
- Entity: Asset
- Field: `sg_status_list`
- 상태 값:
  - `wtg` (Waiting to Start) → `ip` (In Progress) → `fin` (Final)
  - X_Proxy 퍼블리싱 완료 시: `x_proxy_published` 커스텀 상태

**Webhook 알림**:
- 엔드포인트: `/webhook/shotgun-status`
- ShotGrid 상태 변경 시 모든 툴에 브로드캐스트

---

## 🔧 기술 스택

### 기존 활용 컴포넌트
1. **FTP 스캐너**
   - `scan_ftp_assets.py`
   - `ftp_folder_monitor.py`
   - `.asset_index.json` 생성 로직

2. **Webhook Broadcast Server**
   - 위치: `192.168.10.7:8002`
   - FastAPI + WebSocket
   - 이미 구축 완료

3. **WebSocket Client**
   - `websocket_client.py`
   - PySide6 Signal/Slot 통합

4. **Tractor 스킬**
   - Rez 환경: `rez-env tractor`
   - Python API 활용
   - Job/Task/Command 구조

### 신규 개발 필요 항목
1. **X_Proxy 버튼**
   - UI 위치: 액션 버튼 영역
   - 기능: 선택 에셋 검수 요청

2. **Maya 검수 스크립트**
   - Mayapy 스탠드얼론 실행
   - 검수 체크리스트 구현
   - JSON 결과 생성

3. **X_Proxy 퍼블리셔**
   - 파일 복사 로직
   - 버전 관리 시스템
   - 메타데이터 생성

4. **ShotGrid 업데이터**
   - API 통합
   - 상태 매핑 로직
   - 에러 핸들링

---

## 📝 데이터 흐름

```
1. FTP 폴더 스캔 (1분 주기)
   ↓
2. 신규/변경 에셋 감지
   ↓
3. .asset_index.json 업데이트
   ↓
4. UI 테이블 갱신
   ↓
5. 사용자 에셋 선택
   ↓
6. X_Proxy 버튼 클릭
   ↓
7. Tractor Job 생성 (검수)
   ↓
8. Maya 씬 검증 실행
   ↓
9. 검수 결과 JSON 생성
   ↓
10. WebSocket 알림 전송
    ↓
11. 통과 에셋 X_Proxy 퍼블리싱
    ↓
12. ShotGrid 상태 업데이트
    ↓
13. 완료 알림 브로드캐스트
```

---

## 🚀 구현 우선순위

### Phase 1: 기본 파이프라인 (1주)
- [ ] X_Proxy 버튼 UI 추가
- [ ] Maya 검수 스크립트 개발
- [ ] Tractor Job 생성 로직

### Phase 2: 통합 및 자동화 (1주)
- [ ] WebSocket 알림 연동
- [ ] X_Proxy 서버 퍼블리싱
- [ ] 에러 핸들링 및 재시도 로직

### Phase 3: ShotGrid 연동 (3일)
- [ ] ShotGrid API 통합
- [ ] 상태 매핑 및 업데이트
- [ ] 이력 추적 시스템

### Phase 4: 모니터링 및 최적화 (3일)
- [ ] 대시보드 구현
- [ ] 성능 최적화
- [ ] 로깅 및 디버깅 도구

---

## 📌 주의사항

1. **ShotGrid 정책**
   - Asset/Shot 직접 생성 금지
   - 읽기 전용 작업만 수행
   - 상태 업데이트는 승인된 필드만

2. **파일 시스템**
   - 허용된 디렉토리만 접근
   - `/tmp` 임시 파일 사용
   - 프로덕션 데이터 무결성 보장

3. **렌더팜 사용**
   - Priority 설정 준수 (50-200)
   - 리소스 효율적 사용
   - Job 실패 시 자동 재시도 제한

4. **에러 처리**
   - 모든 단계 롤백 가능하게 설계
   - 부분 실패 시 계속 진행 옵션
   - 상세 로그 기록

---

## 🔍 모니터링 지표

1. **처리량**
   - 시간당 검수 에셋 수
   - 평균 검수 시간
   - 성공/실패 비율

2. **시스템 상태**
   - Tractor 큐 대기 시간
   - WebSocket 연결 상태
   - 디스크 사용량

3. **품질 지표**
   - 검수 통과율
   - 재작업 비율
   - 사용자 피드백

---

## 📅 일정 계획

**전체 기간**: 약 3주

- Week 1: Phase 1 (기본 파이프라인)
- Week 2: Phase 2 (통합 및 자동화)
- Week 3: Phase 3-4 (ShotGrid 연동 및 최적화)

**마일스톤**:
- M1: X_Proxy 버튼 동작 확인
- M2: 첫 번째 에셋 검수 성공
- M3: End-to-End 파이프라인 테스트
- M4: 프로덕션 배포

---

## 📚 참고 문서

- Tractor 스킬 사용법: `/storage/.NAS5/rocky9_core/TD/tractor/README.md`
- Webhook Broadcast 매뉴얼: `/core/TD/shotgun_Webhook/webhooks/venv/webhook_broadcast/README.md`
- ShotGrid API 문서: `rez-env shotgun_api3 -- python -c "help(shotgun_api3)"`
- Maya Standalone 가이드: `/storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter/script/README.md`