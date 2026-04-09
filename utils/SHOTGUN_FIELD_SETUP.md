# Shotgun 커스텀 필드 생성 가이드

## 필요한 필드 목록

Asset 엔티티에 다음 커스텀 필드들을 생성해야 합니다:

### 1. vtool_status_list (List 타입)

**필드 이름**: `vtool_status_list`
**표시 이름**: VTool Status
**타입**: List
**설명**: Maya Converter 툴의 Asset 상태

**List 값**:
- `new` - 새로 입고됨
- `wip` - 작업 중
- `x_proxy` - X_proxy에 복사됨
- `x_master` - X_master에 승인됨
- `wait` - 승인 대기
- `none` - 상태 없음

---

### 2. vtool_ftp_latest_date (Text 타입)

**필드 이름**: `vtool_ftp_latest_date`
**표시 이름**: FTP Latest Date
**타입**: Text
**설명**: FTP 최신 입고 날짜 (YYMMDD 형식)
**예시**: `251119`

---

### 3. vtool_current_working_date (Text 타입)

**필드 이름**: `vtool_current_working_date`
**표시 이름**: Current Working Date
**타입**: Text
**설명**: 현재 작업 중인 날짜 버전 (YYMMDD 형식)
**예시**: `251118`

---

### 4. vtool_current_working_proxy_date (Text 타입)

**필드 이름**: `vtool_current_working_proxy_date`
**표시 이름**: Current Working Proxy Date
**타입**: Text
**설명**: 현재 작업 중인 Proxy 날짜 버전 (YYMMDD 형식)
**예시**: `251119`

---

### 5. vtool_current_location (Text 타입)

**필드 이름**: `vtool_current_location`
**표시 이름**: Current Location
**타입**: Text
**설명**: 현재 Asset 위치
**예시**: `ftp`, `x_proxy`, `x_master`

---

### 6. vtool_proxy_mtime (Text 타입)

**필드 이름**: `vtool_proxy_mtime`
**표시 이름**: X_proxy Modify Time
**타입**: Text
**설명**: X_proxy 수정 시간 (YYYY-MM-DD HH:MM:SS 형식)
**예시**: `2025-11-18 15:20:00`

---

### 7. vtool_master_mtime (Text 타입)

**필드 이름**: `vtool_master_mtime`
**표시 이름**: X_master Modify Time
**타입**: Text
**설명**: X_master 수정 시간 (YYYY-MM-DD HH:MM:SS 형식)
**예시**: `2025-11-19 14:00:00`

---

### 8. vtool_recent_history (Text 타입)

**필드 이름**: `vtool_recent_history`
**표시 이름**: Recent History
**타입**: Text
**설명**: 최근 이력 (간단한 문자열)
**예시**: `251118(ftp) → x_proxy → x_master`

---

## Shotgun 웹에서 필드 생성 방법

### 단계별 가이드:

1. **Shotgun 웹사이트 접속**
   - https://m83.shotgunstudio.com 로그인

2. **Admin 메뉴 접근**
   - 우측 상단 프로필 아이콘 클릭
   - "Admin" 선택

3. **필드 관리 페이지 이동**
   - 좌측 메뉴에서 "Fields" 클릭
   - "Asset" 엔티티 선택

4. **새 필드 추가**
   - 우측 상단 "+ Add Field" 버튼 클릭

5. **필드 정보 입력**

   **List 타입 필드 (vtool_status_list):**
   - Field Name: `vtool_status_list`
   - Display Name: `VTool Status`
   - Field Type: `List`
   - List Values:
     - `new`
     - `wip`
     - `x_proxy`
     - `x_master`
     - `wait`
     - `none`
   - Description: `Maya Converter 툴의 Asset 상태`
   - "Create Field" 버튼 클릭

   **Text 타입 필드 (나머지 7개):**
   - Field Name: (위 목록 참고)
   - Display Name: (위 목록 참고)
   - Field Type: `Text`
   - Description: (위 목록 참고)
   - "Create Field" 버튼 클릭

6. **반복**
   - 위 8개 필드 모두 생성할 때까지 4-5단계 반복

---

## 필드 생성 확인

필드가 정상적으로 생성되었는지 확인하려면:

```bash
# 테스트 데이터 삽입 실행
rez-env shotgun_api3 python-3.13 -- python script/shotgun_insert_test_data.py
```

**성공 시 출력**:
```
================================================================================
Shotgun 테스트 데이터 삽입
================================================================================

총 8개 테스트 Asset 생성 예정

✨ 생성: tp_c0078ma_e200_romi_daily
   ✓ 타입: Character
   ✓ 상태: new
   ✓ 위치: ftp

...

================================================================================
삽입 완료
================================================================================
✓ 생성: 8개
✓ 업데이트: 0개
```

---

## Python 스크립트로 필드 생성 (대안)

만약 Shotgun Admin 권한이 있다면 Python 스크립트로도 필드를 생성할 수 있습니다:

```python
from shotgun_api3 import Shotgun

sg = Shotgun("https://m83.shotgunstudio.com",
             script_name="api_test",
             api_key="your_api_key")

# List 타입 필드 생성
sg.schema_field_create("Asset", "list", "vtool_status_list", {
    "display_name": "VTool Status",
    "description": "Maya Converter 툴의 Asset 상태",
    "valid_values": {
        "new": {"value": "new", "bg_color": "#FF5733"},
        "wip": {"value": "wip", "bg_color": "#FFC300"},
        "x_proxy": {"value": "x_proxy", "bg_color": "#3498DB"},
        "x_master": {"value": "x_master", "bg_color": "#2ECC71"},
        "wait": {"value": "wait", "bg_color": "#9B59B6"},
        "none": {"value": "none", "bg_color": "#95A5A6"}
    }
})

# Text 타입 필드들 생성
text_fields = [
    ("vtool_ftp_latest_date", "FTP Latest Date", "FTP 최신 입고 날짜 (YYMMDD)"),
    ("vtool_current_working_date", "Current Working Date", "현재 작업 중인 날짜 (YYMMDD)"),
    ("vtool_current_working_proxy_date", "Current Working Proxy Date", "현재 작업 중인 Proxy 날짜 (YYMMDD)"),
    ("vtool_current_location", "Current Location", "현재 Asset 위치"),
    ("vtool_proxy_mtime", "X_proxy Modify Time", "X_proxy 수정 시간"),
    ("vtool_master_mtime", "X_master Modify Time", "X_master 수정 시간"),
    ("vtool_recent_history", "Recent History", "최근 이력")
]

for field_name, display_name, description in text_fields:
    sg.schema_field_create("Asset", "text", field_name, {
        "display_name": display_name,
        "description": description
    })
```

---

## 문제 해결

### 에러: "Asset.vtool_status_list doesn't exist"

→ 필드가 아직 생성되지 않았습니다. 위 가이드대로 필드를 생성하세요.

### 에러: "Permission denied"

→ Shotgun Admin 권한이 필요합니다. 관리자에게 문의하세요.

### 에러: "Field already exists"

→ 이미 필드가 존재합니다. Shotgun 웹에서 필드 목록을 확인하세요.

---

**작성일**: 2025-11-19
