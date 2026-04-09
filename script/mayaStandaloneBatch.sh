#!/bin/bash
# -*- coding: utf-8 -*-
# mayaStandaloneBatch.sh
# Maya Standalone 실행 Wrapper Script
#
# Usage:
#   mayaStandaloneBatch.sh <scene_file> <scan_mode> <project> <user> <date_ftp>
#
# Example:
#   mayaStandaloneBatch.sh /show/TPM2/scenes/test.mb win TPM2 chulho 251107

# Maya 2025 mayapy 경로
MAYAPY="/usr/autodesk/maya2025/bin/mayapy"

# 스크립트 디렉토리 (이 파일의 위치)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Maya 스캔 스크립트 경로
SCAN_SCRIPT="$SCRIPT_DIR/maya_scan_scene_paths.py"

# 인자 확인
if [ $# -lt 5 ]; then
    echo "Usage: $0 <scene_file> <scan_mode> <project> <user> <date_ftp>"
    echo ""
    echo "Arguments:"
    echo "  scene_file  - Maya scene file path (.ma or .mb)"
    echo "  scan_mode   - Scan mode (win, lin, all)"
    echo "  project     - Project name (e.g., TPM2)"
    echo "  user        - User name (e.g., chulho)"
    echo "  date_ftp    - FTP date from X_proxy column (e.g., 251107)"
    exit 1
fi

SCENE_FILE="$1"
SCAN_MODE="$2"
PROJECT="$3"
SUBMITTED_USER="$4"
DATE_FTP="$5"

# 환경 변수 설정
export SHOW="$PROJECT"
export x_proxy=True
unset OCIO
export OCIO='<MAYA_RESOURCES>/OCIO-configs/Maya2022-default/config.ocio'
# Maya 버전 및 경로 정보 출력
echo "=========================================="
echo "Maya Standalone Batch"
echo "=========================================="
echo "Maya:        $MAYAPY"
echo "Script:      $SCAN_SCRIPT"
echo "Scene:       $SCENE_FILE"
echo "Mode:        $SCAN_MODE"
echo "Project:     $PROJECT"
echo "=========================================="
echo ""

# mayapy 실행
"$MAYAPY" "$SCAN_SCRIPT" "$SCENE_FILE" "$SCAN_MODE" "$PROJECT"
EXIT_CODE=$?

echo "=========================================="
echo "Maya Standalone Exit Code: $EXIT_CODE"
echo "=========================================="

# 알림 전송 (WebSocket 서버로 HTTP POST)
SCENE_BASENAME=$(basename "$SCENE_FILE")
WS_SERVER="http://192.168.10.7:8002/tractor-message"
USER_NAME="$SUBMITTED_USER"  # 툴에서 전달받은 사용자 이름

# Job ID: X_proxy 테이블의 date(ftp) 컬럼 값 사용
JOB_ID="$DATE_FTP"

# Status: 파일 경로에서 작업 유형 판단
if [[ "$SCENE_FILE" == *"/X_proxy/"* ]]; then
    WORK_TYPE="X_proxy"
elif [[ "$SCENE_FILE" == *"/X/"*"master"* ]]; then
    WORK_TYPE="X_master"
else
    WORK_TYPE="Unknown"
fi

# Exit code에 따라 성공/실패 표시 추가
if [ $EXIT_CODE -eq 0 ]; then
    STATUS="${WORK_TYPE}"
else
    STATUS="${WORK_TYPE} (failed)"
fi

# 알림 전송 디버깅 출력
echo "=========================================="
echo "📨 알림 전송 시작"
echo "=========================================="
echo "Server: $WS_SERVER"
echo "Job ID (FTP날짜): $JOB_ID"
echo "Status: $STATUS"
echo "Assets: [$SCENE_BASENAME]"
echo "User: $USER_NAME"
echo "Tool: MayaConverter"
echo ""
echo "실행 curl 명령어:"
echo "curl -X POST \"$WS_SERVER\" \\"
echo "    -H \"Content-Type: application/json\" \\"
echo "    -d '{\"job_id\": \"$JOB_ID\", \"status\": \"$STATUS\", \"assets\": [\"$SCENE_BASENAME\"], \"submitted_by\": \"$USER_NAME\", \"tool_name\": \"MayaConverter\"}'"
echo "=========================================="

# curl로 알림 전송
echo "curl 실행 결과:"
curl -X POST "$WS_SERVER" \
    -H "Content-Type: application/json" \
    -d "{\"job_id\": \"$JOB_ID\", \"status\": \"$STATUS\", \"assets\": [\"$SCENE_BASENAME\"], \"submitted_by\": \"$USER_NAME\", \"tool_name\": \"MayaConverter\"}"
CURL_EXIT_CODE=$?
echo ""
echo "curl exit code: $CURL_EXIT_CODE"

echo "✓ 알림 전송 완료 (백그라운드)"
echo "=========================================="

exit $EXIT_CODE
