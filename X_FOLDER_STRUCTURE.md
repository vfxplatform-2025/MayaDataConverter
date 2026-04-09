# X / X_proxy Master 폴더 구조 완전 가이드

최종 수정일: 2025-11-23

## 📁 기본 구조 (X와 X_proxy 동일)

```
/show/TPM2/X/p46_tpmovie/master/          ← 최종 퍼블리싱
/show/TPM2/X_proxy/p46_tpmovie/master/    ← Proxy/렌더팜용

├── bg/        # Background Assets (15개)
├── ch/        # Character Assets (50개)
├── pr/        # Prop Assets (2개)
└── cam/       # Camera (1개 파일)
```

## 📋 Asset 이름 패턴

```
tp_[type][id][variant]_e200_[description]

예시:
tp_b0056ma_e200_emotionkingdom_int_centerhall
│  │ │  │
│  │ │  └─ Variant (ma, mb, mc, md...)
│  │ └──── ID (4자리 숫자)
│  └────── Type (b=bg, c=ch, p=pr)
└─────────── Project Prefix
```

**Type 코드**:
- `b` = Background (배경)
- `c` = Character (캐릭터)
- `p` = Prop (소품)

**Variant 코드**:
- `ma` = Main/Primary version
- `mb` = Secondary version (low poly, alternative)
- `mc` = Tertiary version
- `md` = Destruction/Damaged version
- `mm` = Modified version

## 🏗️ Asset 내부 표준 구조

```
tp_[asset_name]/
├── *_set.mb                  # 메인 Maya 파일 (필수)
├── *_final.jpg               # 미리보기 이미지
├── *_low_set.mb              # Low poly 버전 (선택)
├── workspace.mel             # Maya workspace 설정
│
├── sourceimages/             # 텍스처 폴더
│   ├── *.jpg
│   ├── *.png
│   └── *.exr
│
├── proxy/                    # Proxy 모델 (경량화)
│   ├── *_proxy.ma
│   └── *_model.ma
│
├── _backup/                  # 백업 파일
│
├── xgen/                     # XGen 데이터 (헤어/털)
│   └── *.xgen
│
├── cache/                    # 캐시 데이터 (일부 Asset)
├── fx/                       # FX 데이터 (일부 Asset)
├── usd/                      # USD 파일 (일부 Asset)
├── facial/                   # Facial 데이터 (일부 Character)
└── images/                   # 추가 이미지 (일부 Asset)
```

## 🌟 공용 폴더 (Asset 패턴 없음)

```
bg/
├── Models/                   # 공용 모델 라이브러리
│   ├── proxy/
│   ├── sea_Shells/
│   └── tree/
│       ├── Acanthophoenix_crinita/
│       ├── Acrocomia_aculeata/
│       ├── Cocos_nucifera/
│       └── Hibiscus_rosa/
│
├── forest_proxy/             # 숲 Proxy
│   ├── proxy/
│   └── sourceimages/
│
└── town_proxy/               # 마을 Proxy
    ├── proxy/
    ├── seakingdom/
    └── sourceimages/
```

## 📊 Asset 통계

| 타입 | Asset 수 | 공용 폴더 | 총 폴더 수 |
|------|---------|----------|----------|
| **bg** | 15개 | 3개 (Models, forest_proxy, town_proxy) | 18개 |
| **ch** | 50개 | 0개 | 50개 |
| **pr** | 2개 | 0개 | 2개 |
| **cam** | - | 1개 파일 (mastercam_set.mb) | - |
| **합계** | **67개** | **3개** | **70개** |

## 🔗 데이터 복사 경로 맵핑

### FTP → X/X_proxy 복사 규칙

```python
# FTP 경로 (날짜별 폴더)
/show/TPM2/management/data/ftp/X/p46_tpmovie/[DATE]/[TYPE]/[ASSET_NAME]/

# 목적지 경로 (날짜 폴더 제거, Asset별로 정리)
/show/TPM2/X/p46_tpmovie/master/[TYPE]/[ASSET_NAME]/
/show/TPM2/X_proxy/p46_tpmovie/master/[TYPE]/[ASSET_NAME]/

# 예시
FTP:     /show/TPM2/management/data/ftp/X/p46_tpmovie/251120/bg/tp_b0062ma_*/
   ↓
X:       /show/TPM2/X/p46_tpmovie/master/bg/tp_b0062ma_*/
X_proxy: /show/TPM2/X_proxy/p46_tpmovie/master/bg/tp_b0062ma_*/
```

### 복사 시 주의사항

1. **전체 폴더 구조 유지**: sourceimages, proxy, xgen 등 모든 하위 폴더 포함
2. **파일 권한 유지**: 실행 권한, 소유자 정보 보존
3. **기존 파일 처리**:
   - 같은 Asset이 이미 존재하면 **덮어쓰기** (최신 버전으로 업데이트)
   - 백업이 필요한 경우 `_backup/` 폴더로 이동
4. **심볼릭 링크 처리**: 링크는 복사하지 않고 실제 파일 복사

## 📝 Asset 샘플

### Background Asset 예시

**tp_b0056ma_e200_emotionkingdom_int_centerhall** (200MB)
```
├── tp_b0056ma_e200_emotionkingdom_int_centerhall_set.mb  (200MB)
├── tp_b0056ma_e200_emotionkingdom_int_centerhall_final.jpg (2.8MB)
├── workspace.mel
├── proxy/          (35개 파일, .ma 형식)
└── sourceimages/   (400개 텍스처, .jpg/.png/.exr)
```

### Character Asset 예시

**tp_c0078ma_e200_romi_daily** (77MB)
```
├── tp_c0078ma_e200_romi_daily_set.mb  (77MB)
├── tp_c0078ma_e200_romi_daily_final.jpg (3.4MB)
├── workspace.mel
├── _backup/        (이전 버전)
├── sourceimages/   (250개 텍스처)
└── xgen/          (헤어 데이터)
```

### Prop Asset 예시

**tp_p0091ma_e200_compact**
```
├── tp_p0091ma_e200_compact_set.mb
├── tp_p0091ma_e200_compact_final.jpg
├── _backup/
└── sourceimages/
```

## 🗂️ FTP 폴더 구조 (날짜별)

### 전체 날짜 폴더 목록

```
/show/TPM2/management/data/ftp/X/p46_tpmovie/
├── 251103/
├── 251106/
├── 251107/
├── 251110/
├── 251111/
├── 251112/
├── 251114/
├── 251117/
├── 251119/
└── 251120/
```

### FTP 폴더 구조 패턴 (3가지)

#### **패턴 1: 타입별 구조** (가장 일반적)

```
/show/TPM2/management/data/ftp/X/p46_tpmovie/[DATE]/[TYPE]/[ASSET]

예시:
251110/
├── bg/
│   ├── town_proxy/                                         # 공용 폴더
│   ├── tp_b0062ma_e200_leviuscastle_int_grandhall/
│   ├── tp_b0062mb_e200_leviuscastle_int_grandhall_low/
│   └── ...
└── ch/
    ├── tp_c0078ma_e200_romi_daily/
    └── ...

적용 날짜: 251103, 251107, 251110, 251111, 251112, 251114, 251117, 251120
```

**복사 규칙**:
```
FTP:  /show/TPM2/management/data/ftp/X/p46_tpmovie/[DATE]/bg/tp_b0062ma_*/
  ↓
X:    /show/TPM2/X/p46_tpmovie/master/bg/tp_b0062ma_*/
```

#### **패턴 2: master 폴더 직접 사용** (X/X_proxy와 동일 구조)

```
/show/TPM2/management/data/ftp/X/p46_tpmovie/[DATE]/master/[TYPE]/[ASSET]

예시:
251106/
└── master/
    ├── bg/
    │   ├── Models/                                 # 공용 폴더
    │   ├── forest_proxy/                           # 공용 폴더
    │   └── tp_b0074ma_e200_twinkle_island/
    ├── ch/
    │   ├── tp_c0078ma_e200_romi_daily/
    │   └── ...
    ├── pr/
    └── cam/

적용 날짜: 251106만 해당
```

**복사 규칙**:
```
FTP:  /show/TPM2/management/data/ftp/X/p46_tpmovie/251106/master/bg/tp_b0074ma_*/
  ↓
X:    /show/TPM2/X/p46_tpmovie/master/bg/tp_b0074ma_*/
```

#### **패턴 3: 혼합 구조** (예외적, 잘못 업로드)

```
/show/TPM2/management/data/ftp/X/p46_tpmovie/[DATE]/

예시:
251119/
├── bg/
│   ├── Models/                                             # 공용 폴더
│   └── tp_b0057ma_e200_kite_submarine_int/
├── fx/                                                     # 빈 폴더
└── tp_b0076mb_e200_seakingdom_seabed_town/                 # 잘못된 위치 (bg 안에 있어야 함)

적용 날짜: 251119만 해당
```

**복사 규칙**:
```
# 정상 위치 Asset
FTP:  /show/TPM2/management/data/ftp/X/p46_tpmovie/251119/bg/tp_b0057ma_*/
  ↓
X:    /show/TPM2/X/p46_tpmovie/master/bg/tp_b0057ma_*/

# 잘못된 위치 Asset (bg 타입으로 추정하여 복사)
FTP:  /show/TPM2/management/data/ftp/X/p46_tpmovie/251119/tp_b0076mb_*/
  ↓
X:    /show/TPM2/X/p46_tpmovie/master/bg/tp_b0076mb_*/
```

### FTP 공용 폴더

**공용 폴더**: Asset 패턴(`tp_*`)에 맞지 않는 라이브러리

| 폴더 이름 | 타입 | 발견된 날짜 | 내용 |
|-----------|------|------------|------|
| **Models** | bg | 251106, 251119, 251120 | proxy/, sea_Shells/, tree/ |
| **forest_proxy** | bg | 251106 | proxy/, sourceimages/ |
| **town_proxy** | bg | 251110 | proxy/, seakingdom/, sourceimages/ |

**복사 규칙**: 모든 날짜의 공용 폴더를 병합
```
FTP:  /show/TPM2/management/data/ftp/X/p46_tpmovie/251106/master/bg/Models/
      /show/TPM2/management/data/ftp/X/p46_tpmovie/251119/bg/Models/
      /show/TPM2/management/data/ftp/X/p46_tpmovie/251120/bg/Models/
  ↓ (병합)
X:    /show/TPM2/X/p46_tpmovie/master/bg/Models/
```

## 📌 복사 로직 설계 가이드

### 1. Asset 매칭

```python
# FTP에서 스캔한 Asset 이름
ftp_asset = "tp_b0062ma_e200_leviuscastle_int_grandhall"

# X/X_proxy에서 매칭
x_path = f"/show/TPM2/X/p46_tpmovie/master/bg/{ftp_asset}"
x_proxy_path = f"/show/TPM2/X_proxy/p46_tpmovie/master/bg/{ftp_asset}"
```

### 2. 복사 전 체크리스트

- [ ] FTP Asset JSON 파일 확인 (`.asset_index.json`)
- [ ] Asset 타입 확인 (bg, ch, pr)
- [ ] Maya 파일 존재 확인 (`*_set.mb`)
- [ ] 목적지 폴더 존재 확인
- [ ] 디스크 공간 확인

### 3. 복사 후 검증

- [ ] 파일 개수 일치
- [ ] 파일 크기 일치
- [ ] Maya 파일 열림 확인
- [ ] Texture 경로 확인

## 🔄 업데이트 히스토리

- **2025-11-23**: 초기 문서 작성
  - X/X_proxy master 폴더 구조 파악
  - Asset 내부 구조 분석
  - FTP 복사 경로 맵핑 정의
