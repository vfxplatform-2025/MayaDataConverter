#!/bin/bash
# FTP Asset Scanner - Cron Job 실행 스크립트
# 1. FTP 폴더 감지 (JSON 생성)
# 2. JSON이 없는 날짜 폴더 복사 (미처리 폴더 전체)
#    - 확장자 소문자 변환 (JPG → jpg)
#    - 백그라운드 복사 프로세스 실행 (10분 대기 후)
#    - 이메일 리포트 발송 (copy_with_delay.py에서)
# 3. 비정상 구조 알림

# 스크립트 디렉토리
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_SCRIPT="${SCRIPT_DIR}/scan_ftp_assets.py"
NOTIFY_SCRIPT="${SCRIPT_DIR}/notify_invalid_structure.py"
COPY_SCRIPT="${SCRIPT_DIR}/copy_with_delay.py"
EMAIL_SCRIPT="${SCRIPT_DIR}/send_email_report.py"
LOWERCASE_SCRIPT="${SCRIPT_DIR}/lowercase_extensions.sh"

# FTP 경로
FTP_ROOT="/show/TPM2/management/data/ftp/X/p46_tpmovie"

# Python 환경변수 (shotgun_api3)
export PYTHONPATH="/storage/.NAS5/core/Linux/APPZ/packages/shotgun_api3/3.9.0/python-3/python:${PYTHONPATH}"

# 로그 디렉토리
LOG_DIR="/core/log/crondtool"
LOG_FILE="${LOG_DIR}/ftp_scanner_$(date +%Y%m%d).log"

# 로그 디렉토리 생성
mkdir -p "${LOG_DIR}"

# 로그 함수
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "${LOG_FILE}"
}

# 에러 로그 함수
error_log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $1" | tee -a "${LOG_FILE}" >&2
}

# 시작 로그
START_TIME=$(date +%s)
log "=========================================="
log "FTP Asset Scanner 실행 시작"
log "=========================================="

# Python 스크립트 존재 확인
if [ ! -f "${PYTHON_SCRIPT}" ]; then
    error_log "Python 스크립트 없음: ${PYTHON_SCRIPT}"
    exit 1
fi

# [STEP 1] FTP 스캔 (JSON 생성)
log "FTP 스캔"
log "  Python: $(which /usr/bin/python3.11) ($(/usr/bin/python3.11 --version 2>&1))"
log "  Script: ${PYTHON_SCRIPT}"

SCAN_OUTPUT=$(/usr/bin/python3.11 "${PYTHON_SCRIPT}" --quiet 2>&1)
SCAN_EXIT=$?

if [ ${SCAN_EXIT} -eq 0 ]; then
    log "[FTP 스캔] 완료"
else
    error_log "[FTP 스캔] 실패 (Exit: ${SCAN_EXIT})"
    error_log "  출력: ${SCAN_OUTPUT}"
    exit 1
fi

# [STEP 2] .processed_dates에 없는 날짜 폴더 복사 실행
PROCESSED_DATES_FILE="${FTP_ROOT}/.processed_dates"

# 날짜 형식 폴더 찾기 (6자리 숫자: YYMMDD)
for DATE_FOLDER in $(ls -d ${FTP_ROOT}/[0-9][0-9][0-9][0-9][0-9][0-9] 2>/dev/null | xargs -n1 basename); do
    DATE_PATH="${FTP_ROOT}/${DATE_FOLDER}"

    # .processed_dates에 없는 날짜만 처리
    if ! grep -q "^${DATE_FOLDER}$" "${PROCESSED_DATES_FILE}" 2>/dev/null; then
        log "[미처리 폴더 발견] ${DATE_FOLDER}"

        # 확장자 소문자 변환
        if [ -f "${LOWERCASE_SCRIPT}" ]; then
            "${LOWERCASE_SCRIPT}" "${DATE_PATH}" -r > /dev/null 2>&1
        fi

        # 락 파일로 중복 실행 방지 (개선된 버전)
        LOCK_FILE="${FTP_ROOT}/.copy_lock_${DATE_FOLDER}"
        
        if [ -f "${LOCK_FILE}" ]; then
            # 락 파일의 나이 확인 (생성된 지 2시간 이상이면 자동 제거)
            LOCK_AGE=$(($(date +%s) - $(stat -c %Y "${LOCK_FILE}" 2>/dev/null || echo 0)))
            MAX_LOCK_AGE=7200  # 2시간
            
            if [ ${LOCK_AGE} -gt ${MAX_LOCK_AGE} ]; then
                log "[복사] 오래된 락 파일 자동 제거 (${LOCK_AGE}초 경과): ${DATE_FOLDER}"
                rm -f "${LOCK_FILE}"
            else
                LOCK_PID=$(cat "${LOCK_FILE}" 2>/dev/null)
                if [ -n "${LOCK_PID}" ] && kill -0 "${LOCK_PID}" 2>/dev/null; then
                    log "[복사] 이미 실행 중 (PID: ${LOCK_PID}), 스킵: ${DATE_FOLDER}"
                    return  # 이 날짜 폴더 처리 스킵
                else
                    log "[복사] 종료된 프로세스의 락 파일 제거 (PID: ${LOCK_PID}): ${DATE_FOLDER}"
                    rm -f "${LOCK_FILE}"
                fi
            fi
        fi
        
        # 락 파일이 없거나 제거된 경우 복사 시작
        if [ ! -f "${LOCK_FILE}" ]; then
            nohup /usr/bin/python3.11 "${COPY_SCRIPT}" --date "${DATE_FOLDER}" >> "${LOG_DIR}/ftp_copy_${DATE_FOLDER}.log" 2>&1 &
            echo $! > "${LOCK_FILE}"
            log "[복사] 시작: ${DATE_FOLDER} (PID: $!)"
        fi
    fi
done

# [STEP 3] 이메일은 copy_with_delay.py에서 새 에셋 복사 완료 후 발송

# [STEP 4] 비정상 폴더 구조 확인 및 알림
if [ -f "${NOTIFY_SCRIPT}" ]; then
    /usr/bin/python3.11 "${NOTIFY_SCRIPT}" --check-only > /dev/null 2>&1
    if [ $? -eq 1 ]; then
        /usr/bin/python3.11 "${NOTIFY_SCRIPT}" --send --quiet > /dev/null 2>&1
        log "[비정상 구조] 알림 발송"
    fi
fi

# [STEP 5] 오래된 로그 파일 정리
find "${LOG_DIR}" -name "ftp_scanner_*.log" -type f -mtime +30 -delete 2>/dev/null
find "${LOG_DIR}" -name "ftp_copy_*.log" -type f -mtime +30 -delete 2>/dev/null

# 종료 로그
END_TIME=$(date +%s)
TOTAL_TIME=$((END_TIME - START_TIME))
log "=========================================="
log "FTP Asset Scanner 종료"
log "총 실행 시간: ${TOTAL_TIME}초"
log "=========================================="
