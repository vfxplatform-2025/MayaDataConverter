# FTP Scanner Crontab 설정 가이드

## 📋 개요
FTP Asset Scanner를 cron job으로 등록하여 1분마다 자동 실행

---

## 🚀 Crontab 등록 방법

### 1. Crontab 편집기 열기
```bash
crontab -e
```

### 2. 다음 줄 추가 (1분마다 실행)
```bash
* * * * * /storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/automation/data_scanner/run_ftp_scanner.sh
```

### 3. 저장 및 종료
- vi 편집기: `:wq` + Enter
- nano 편집기: Ctrl+X, Y, Enter

### 4. Crontab 등록 확인
```bash
crontab -l
```

---

## ⏰ Cron 주기 설정 예시

### 1분마다 실행
```
* * * * * /path/to/run_ftp_scanner.sh
```

### 5분마다 실행
```
*/5 * * * * /path/to/run_ftp_scanner.sh
```

### 10분마다 실행
```
*/10 * * * * /path/to/run_ftp_scanner.sh
```

### 매시 정각 실행
```
0 * * * * /path/to/run_ftp_scanner.sh
```

### 매일 오전 9시 실행
```
0 9 * * * /path/to/run_ftp_scanner.sh
```

---

## 📝 Cron 표현식 설명

```
* * * * * command
│ │ │ │ │
│ │ │ │ └─── 요일 (0-7, 0=일요일, 7=일요일)
│ │ │ └───── 월 (1-12)
│ │ └─────── 일 (1-31)
│ └───────── 시 (0-23)
└─────────── 분 (0-59)
```

---

## 🔍 로그 확인

### 최신 로그 파일 확인
```bash
# 오늘 날짜 로그
tail -f /storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/logs/data_scanner_$(date +%Y%m%d).log
```

### 전체 로그 목록
```bash
ls -lh /storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/logs/
```

### 로그 내용 검색
```bash
# 에러 로그만 확인
grep "ERROR" /storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/logs/data_scanner_*.log

# 완료 메시지 확인
grep "실행 완료" /storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/logs/data_scanner_*.log
```

---

## 🛑 Cron Job 관리

### Cron Job 목록 확인
```bash
crontab -l
```

### Cron Job 일시 중지
```bash
# crontab 편집
crontab -e

# 해당 줄 앞에 # 추가 (주석 처리)
# * * * * * /path/to/run_ftp_scanner.sh
```

### Cron Job 완전 삭제
```bash
crontab -e

# 해당 줄 삭제 후 저장
```

### Cron 서비스 상태 확인
```bash
# Cron 데몬 실행 여부
systemctl status crond

# Cron 로그 확인 (시스템 레벨)
sudo tail -f /var/log/cron
```

---

## 🧪 수동 테스트

### Shell Script 직접 실행
```bash
cd /storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/script
./run_ftp_scanner.sh
```

### Python 스크립트 직접 실행
```bash
cd /storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/script
python3 scan_ftp_assets.py --save-json
```

---

## 📊 생성되는 파일

### 1. 날짜별 Asset JSON
```
/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/.asset_index.json
/show/TPM2/management/data/ftp/X/p46_tpmovie/251106/.asset_index.json
/show/TPM2/management/data/ftp/X/p46_tpmovie/251119/.asset_index.json
...
```

**특징**:
- 이미 존재하는 JSON은 스킵 (중복 생성 방지)
- 새로운 날짜 폴더에만 JSON 생성

### 2. 전체 배포 현황 JSON (숨김 파일)
```
/show/TPM2/management/data/ftp/X/p46_tpmovie/.asset_distribution.json
```

**특징**:
- 매번 덮어쓰기 (최신 배포 현황 반영)
- Asset별로 어떤 날짜들에 배포되었는지 추적

---

## ✅ 설치 체크리스트

- [ ] Python 스크립트 수정 완료 (`scan_ftp_assets.py`)
- [ ] Shell Script 생성 완료 (`run_ftp_scanner.sh`)
- [ ] Shell Script 실행 권한 부여 (`chmod +x`)
- [ ] 로그 디렉토리 생성 확인
- [ ] Shell Script 수동 실행 테스트
- [ ] Crontab 등록
- [ ] Crontab 목록 확인 (`crontab -l`)
- [ ] 1-2분 대기 후 로그 파일 생성 확인
- [ ] JSON 파일 생성 확인

---

## 🚨 문제 해결

### Cron이 실행되지 않을 때
```bash
# 1. Cron 서비스 재시작
sudo systemctl restart crond

# 2. Cron 로그 확인
sudo tail -f /var/log/cron

# 3. Shell Script 경로 확인
ls -l /storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/automation/data_scanner/run_ftp_scanner.sh

# 4. Python 경로 확인
which python3
```

### 권한 문제
```bash
# Shell Script 실행 권한
chmod +x /storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/automation/data_scanner/run_ftp_scanner.sh

# 로그 디렉토리 권한
chmod 755 /storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/logs
```

### FTP 경로 접근 불가
```bash
# FTP 경로 존재 확인
ls -l /show/TPM2/management/data/ftp/X/p46_tpmovie/

# 권한 확인
ls -ld /show/TPM2/management/data/ftp/X/p46_tpmovie/
```

---

## 📌 참고사항

1. **로그 보관 기간**: 30일 (자동 삭제)
2. **실행 주기**: 1분 권장 (필요 시 조정 가능)
3. **JSON 생성 규칙**:
   - 날짜별 JSON은 이미 존재하면 스킵
   - 배포 현황 JSON은 매번 갱신
4. **성능**: FTP 전체 스캔은 수초 이내 완료 (폴더 수에 따라 다름)

---

## 📞 문의

문제 발생 시:
1. 로그 파일 확인
2. 수동 실행으로 테스트
3. Cron 로그 확인 (`/var/log/cron`)
