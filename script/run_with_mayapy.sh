#!/bin/bash
# PyCharm에서 현재 파일을 mayapy로 실행하는 스크립트
# Rez 환경을 사용하여 Maya 2025 실행

FILE_PATH="$1"
MAYA_PATH="$2"

if [ -z "$FILE_PATH" ]; then
    echo "Usage: $0 <python_file> <maya_file>"
    exit 1
fi

if [ ! -f "$FILE_PATH" ]; then
    echo "Error: File not found: $FILE_PATH"
    exit 1
fi

if [ -z "$MAYA_PATH" ]; then
    echo "Warning: No MAYA_PATH provided. Running mayapy without a Maya file..."
fi

echo "Running $FILE_PATH with mayapy (Rez environment)..."
echo "MAYA_PATH = $MAYA_PATH"
echo "─────────────────────────────────────────"

export SHOW=TPM2
export x_proxy=True
export OCIO='<MAYA_RESOURCES>/OCIO-configs/Maya2022-default/config.ocio'
# Rez 환경으로 mayapy 실행
rez-env maya-2025 tractor maya_inhouse tdcore python-3.11 shotgun_api3 -- \
    mayapy "$FILE_PATH" "$MAYA_PATH"

EXIT_CODE=$?
echo "─────────────────────────────────────────"
echo "Exit code: $EXIT_CODE"

exit $EXIT_CODE

