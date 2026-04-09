# FTP 데이터 복사 규칙 및 폴더 구조

## 📋 개요

FTP로 전달받은 에셋 데이터를 X_proxy 및 X(Master) 폴더로 복사하는 규칙을 정리한 문서입니다.

---

## 📂 폴더 구조

### 경로 정의

| 명칭 | 실제 경로 |
|------|----------|
| FTP | `/show/TPM2/management/data/ftp/X/p46_tpmovie/{날짜}/` |
| X_proxy | `/show/TPM2/X_proxy/p46_tpmovie/master/{타입}/{에셋}/` |
| X (Master) | `/show/TPM2/X/p46_tpmovie/master/{타입}/{에셋}/` |

### FTP 폴더 구조 규칙

**허용된 루트 폴더:**
```
{날짜}/
├── ch/          # Character
├── bg/          # Background/Environment
├── cam/         # Camera
├── pr/          # Prop
└── master/      # master 하위에 ch, bg, cam, pr
    ├── ch/
    ├── bg/
    ├── cam/
    └── pr/
```

**허용된 폴더 목록:** `['ch', 'bg', 'cam', 'pr', 'master']`

### 비정상 폴더 예시

```
251125/bg_proxy/     ❌ (bg_proxy는 허용되지 않음)
251119/fx/           ❌ (fx는 허용되지 않음)
```

---

## 📦 에셋 분류

### 일반 에셋

**패턴:** `tp_[bcpr]####[a-z]{2}_e###_*`

**예시:**
- `tp_c0078ma_e200_romi_daily` (Character)
- `tp_b0092ma_e200_musical_undersea_a` (Background)
- `tp_p0091ma_e200_compact` (Prop)

### 공용 폴더

**목록:** `['Models', 'forest_proxy', 'town_proxy', 'Landscape', 'sea_plant']`

공용 폴더는 mb 파일을 제외하지 않고 전체 복사합니다.

---

## 🔄 복사 규칙

### 1차 복사 (크론 자동화: FTP → X_proxy)

| 항목 | 내용 |
|------|------|
| 소스 | FTP |
| 목적지 | X_proxy |
| 방식 | 전체 복사 (mb 포함) |
| 트리거 | 크론 자동 |

```bash
# 전체 복사
rsync -av '{FTP}/{타입}/{에셋}/' '{X_proxy}/{타입}/{에셋}/'
```

### 2차 복사 (X_MASTER 버튼: FTP + X_proxy → X)

#### 일반 에셋

| Step | 소스 | 목적지 | 복사 내용 |
|------|------|--------|----------|
| 1 | FTP | X | mb 제외 (sourceimages, jpg 등) |
| 2 | X_proxy | X | mb 파일만 |

```bash
# Step 1: FTP → X (mb 제외)
rsync -av --exclude='*.mb' '{FTP}/{타입}/{에셋}/' '{X}/{타입}/{에셋}/'

# Step 2: X_proxy → X (mb만)
rsync -av --include='*.mb' --include='*/' --exclude='*' '{X_proxy}/{타입}/{에셋}/' '{X}/{타입}/{에셋}/'
```

#### 공용 폴더

| Step | 소스 | 목적지 | 복사 내용 |
|------|------|--------|----------|
| 1 | FTP | X | 전체 복사 (mb 포함) |

```bash
# 전체 복사 (mb 포함)
rsync -av '{FTP}/bg/{공용폴더}/' '{X}/bg/{공용폴더}/'
```

### 특수 케이스: FTP에 mb만 있는 경우

- Step 1: 스킵 (복사할 파일 없음)
- Step 2: X_proxy → X (mb만) 실행

---

## ⚠️ 비정상 구조 감지

### 감지 대상

| 유형 | 설명 | 예시 |
|------|------|------|
| unexpected_root_folder | 허용되지 않은 루트 폴더 | bg_proxy, fx |
| invalid_asset_name | 에셋명 패턴 불일치 | (향후 추가) |

### 생성 파일

**경로:** `/show/TPM2/management/data/ftp/X/p46_tpmovie/.invalid_structure.json`

```json
{
  "generated_time": "2025-11-26 19:52:40",
  "total_invalid_count": 2,
  "invalid_items": [
    {
      "date": "251125",
      "invalid_path": "...",
      "folder_name": "bg_proxy",
      "folder_type": "unexpected_root_folder",
      "contents": ["Landscape", "sea_plant"],
      "message": "규칙에 맞지 않는 폴더 구조 - 복사되지 않음",
      "note": "담당자 확인 필요"
    }
  ],
  "summary_by_date": {"251125": 1}
}
```

---

## 📁 관련 스크립트

| 스크립트 | 역할 |
|---------|------|
| `scan_ftp_assets.py` | FTP 에셋 스캔, JSON 생성, 비정상 구조 감지 |
| `run_ftp_scanner.sh` | 크론 실행용 래퍼 스크립트 |
| `notify_invalid_structure.py` | 비정상 구조 알림 전송 |
| `xmaster_copy_service.py` | X_Master 복사 서비스 (2차 복사) |

---

## 📊 생성되는 JSON 파일

| 파일명 | 위치 | 설명 |
|--------|------|------|
| `.asset_index.json` | 각 날짜 폴더 | 해당 날짜의 에셋 목록 |
| `.asset_distribution.json` | FTP 루트 | 전체 에셋 배포 현황 |
| `.invalid_structure.json` | FTP 루트 | 비정상 폴더 구조 목록 |

---

## 📅 업데이트 이력

- **2025-11-26**: 최초 작성, 비정상 구조 감지 기능 추가
