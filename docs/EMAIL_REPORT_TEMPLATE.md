# FTP Asset Report 이메일 템플릿

> 생성일: 2025-11-26
> 용도: FTP 에셋 배포 현황 이메일 리포트

## 📧 이메일 구성

### 1. 헤더 섹션
- 제목: `📦 FTP Asset Distribution Report`
- 날짜 및 발송 시간 표시
- 배경: 흰색 카드 + 그림자

### 2. 신규 데이터 섹션 `📅 [YYMMDD] 신규 데이터`
- 스캔 시간, 에셋 수, 공용 폴더 수
- 테이블: Asset Name | Type | Maya Files
- 타입별 색상 구분:
  - Character (ch): 빨간색 `#e74c3c`
  - Background (bg): 초록색 `#27ae60`
  - Prop (pr): 보라색 `#9b59b6`
  - Camera (cam): 주황색 `#f39c12`

### 3. 전체 배포 현황 섹션 `📊 전체 배포 현황 요약`
- 요약 박스: 총 에셋 | 2회 이상 배포 | 공용 폴더
- 전체 에셋 테이블: Asset Name | Type | 배포횟수 | 배포 날짜

### 4. 푸터
- 자동 발송 안내
- 문의처: TD팀

---

## 🎨 CSS 스타일

```css
body {
    font-family: 'Malgun Gothic', Arial, sans-serif;
    background-color: #f5f5f5;
    padding: 20px;
}

.container {
    max-width: 900px;
    margin: 0 auto;
    background: white;
    padding: 30px;
    border-radius: 8px;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

h1 {
    color: #2c3e50;
    border-bottom: 3px solid #3498db;
    padding-bottom: 10px;
}

h2 {
    color: #34495e;
    margin-top: 30px;
}

.summary {
    background: #ecf0f1;
    padding: 15px;
    border-radius: 5px;
    margin: 20px 0;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin: 15px 0;
}

th {
    background: #3498db;
    color: white;
    padding: 12px;
    text-align: left;
}

td {
    padding: 10px;
    border-bottom: 1px solid #ddd;
}

tr:hover {
    background: #f8f9fa;
}

/* 타입별 색상 */
.type-ch { color: #e74c3c; font-weight: bold; }
.type-bg { color: #27ae60; font-weight: bold; }
.type-pr { color: #9b59b6; font-weight: bold; }
.type-cam { color: #f39c12; font-weight: bold; }

.footer {
    margin-top: 30px;
    padding-top: 20px;
    border-top: 1px solid #ddd;
    color: #7f8c8d;
    font-size: 12px;
}
```

---

## 📱 Google Chat Cards V2 형식

### 구조
```json
{
  "cardsV2": [{
    "cardId": "ftp-report-YYMMDD",
    "card": {
      "header": {
        "title": "FTP Asset Distribution Report",
        "subtitle": "날짜: YYMMDD",
        "imageUrl": "https://fonts.gstatic.com/s/i/short-term/release/googlesymbols/inventory_2/default/48px.svg",
        "imageType": "CIRCLE"
      },
      "sections": [
        { "header": "📦 FTP Asset Report", "widgets": [...] },
        { "header": "📅 [YYMMDD] 신규 에셋", "widgets": [...] },
        { "header": "📊 전체 배포 현황", "widgets": [...] }
      ]
    }
  }]
}
```

### 사용 위젯
- `decoratedText`: 아이콘 + 라벨 + 텍스트
- `textParagraph`: 긴 텍스트 (HTML 지원: `<b>`, `\n`)
- `columns`: 3컬럼 레이아웃

### 아이콘
- `CALENDAR`: 날짜
- `CLOCK`: 시간
- `STAR`: 신규 데이터

---

## 📂 관련 파일

| 파일 | 설명 |
|------|------|
| `automation/data_scanner/send_email_report.py` | 이메일/Google Chat 발송 스크립트 |
| `config/config.json` | 이메일 설정 (수신자, SMTP 서버) |
| `automation/data_scanner/display_ftp_report.py` | 텍스트 리포트 생성 |

---

## 🔧 사용법

```bash
# 리포트 발송
python3 send_email_report.py

# 미리보기 (발송 안함)
python3 send_email_report.py --dry-run

# 특정 날짜 리포트
python3 send_email_report.py --date 251126
```

---

## 📝 예시 출력

### 이메일 미리보기
```
====================================================================================================
                                       📅 [251126] 신규 데이터 리포트
====================================================================================================
스캔 시간: 2025-11-26 19:52:40
에셋 수: 3개 | 공용 폴더: 0개

----------------------------------------------------------------------------------------------------
📦 신규 에셋 목록
----------------------------------------------------------------------------------------------------
Asset Name                                         Type   Maya Files Textures
----------------------------------------------------------------------------------------------------

[Background] - 1개
  tp_b0062ma_e200_leviuscastle_int_grandhall       bg     1          -

[Character] - 2개
  tp_c0099mf_e200_extra_fish_f                     ch     1          -
  tp_c0133ma_e200_butterfly                        ch     0          -
```
