#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
X_Proxy Processor
X_Proxy 버튼 클릭 시 백업 및 Maya 검사 처리
"""

import os
import shutil
import logging
import subprocess
from pathlib import Path
from typing import Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)


def convert_xproxy_to_backup(xproxy_path: str) -> str:
    """
    X_Proxy/X_Master 경로를 백업 경로로 변환

    Args:
        xproxy_path: X_Proxy 또는 X_Master 경로
            예: /show/TPM2/X_proxy/p46_tpmovie/master/ch/tp_c0082ma_e200_kite/tp_c0082ma_e200_kite_set.mb
            예: /show/TPM2/X_master/p46_tpmovie/master/ch/tp_c0082ma_e200_kite/tp_c0082ma_e200_kite_set.mb

    Returns:
        str: 백업 경로
            예: /storage/show/TPM2/X/p46_tpmovie/master/ch/tp_c0082ma_e200_kite/_backup/tp_c0082ma_e200_kite_set.mb
    """
    # X_Proxy 또는 X_Master 경로 감지
    xproxy_base = "/show/TPM2/X_proxy"
    xmaster_base = "/show/TPM2/X_master"
    backup_base = "/storage/show/TPM2/X"

    # 상대 경로 추출
    if xproxy_path.startswith(xproxy_base):
        relative_path = xproxy_path.replace(xproxy_base, "").lstrip('/')
    elif xproxy_path.startswith(xmaster_base):
        relative_path = xproxy_path.replace(xmaster_base, "").lstrip('/')
    else:
        logger.warning(f"X_Proxy/X_Master 경로 형식이 아닙니다: {xproxy_path}")
        return xproxy_path

    # /p46_tpmovie/master/ch/tp_c0082ma_e200_kite/tp_c0082ma_e200_kite_set.mb

    # 파일명과 디렉토리 분리
    path_parts = Path(relative_path).parts
    # ('p46_tpmovie', 'master', 'ch', 'tp_c0082ma_e200_kite', 'tp_c0082ma_e200_kite_set.mb')

    if len(path_parts) < 2:
        logger.error(f"경로 구조가 올바르지 않습니다: {xproxy_path}")
        return xproxy_path

    # 파일명 제외한 디렉토리 부분
    dir_parts = path_parts[:-1]
    filename = path_parts[-1]

    # 백업 경로 생성
    # /storage/show/TPM2/X/p46_tpmovie/master/ch/tp_c0082ma_e200_kite/_backup/tp_c0082ma_e200_kite_set.mb
    backup_dir = os.path.join(backup_base, *dir_parts, "_backup")
    backup_path = os.path.join(backup_dir, filename)

    return backup_path


def backup_file(source_path: str, backup_path: str) -> bool:
    """
    파일을 백업 경로로 복사

    Args:
        source_path: 원본 파일 경로
        backup_path: 백업 파일 경로

    Returns:
        bool: 성공 여부
    """
    try:
        # 백업 디렉토리 생성
        backup_dir = os.path.dirname(backup_path)
        os.makedirs(backup_dir, exist_ok=True)

        # 파일 복사
        shutil.copy2(source_path, backup_path)
        logger.info(f"✓ 백업 완료: {source_path} → {backup_path}")
        return True

    except Exception as e:
        logger.error(f"✗ 백업 실패: {e}")
        return False


def create_local_batch_script(
    scene_file: str,
    scan_mode: str = "win",
    project: str = "TPM2"
) -> Optional[str]:
    """
    로컬 Maya 검사용 배치 스크립트 생성

    Args:
        scene_file: Maya 씬 파일 경로
        scan_mode: 스캔 모드 ('win', 'lin', 'all')
        project: 프로젝트 이름

    Returns:
        Optional[str]: 생성된 배치 스크립트 경로
    """
    # 스크립트 저장 경로
    script_dir = Path("/tmp/maya_scan_scripts")
    script_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    script_name = f"maya_scan_{timestamp}.sh"
    script_path = script_dir / script_name

    # Maya 스캔 스크립트 경로
    maya_scan_script = Path(__file__).resolve().parents[2] / "script" / "maya_scan_scene_paths.py"

    # 배치 스크립트 내용 생성
    script_content = f"""#!/bin/bash
# Maya Scene Path Scan - Local Execution
# Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

SCENE_FILE="{scene_file}"
SCAN_MODE="{scan_mode}"
PROJECT="{project}"

echo "=========================================="
echo "Maya Scene Path Scan (Local)"
echo "=========================================="
echo "Scene File: $SCENE_FILE"
echo "Scan Mode: $SCAN_MODE"
echo "Project: $PROJECT"
echo "=========================================="
echo ""

# 환경 변수 설정
export SHOW={project}
export x_proxy=True
unset OCIO

# Rez 환경으로 mayapy 실행
rez-env maya-2025 tractor maya_inhouse tdcore python-3.11 shotgun_api3 -- \\
    mayapy "{maya_scan_script}" "$SCENE_FILE" "$SCAN_MODE" "$PROJECT"

EXIT_CODE=$?

echo ""
echo "=========================================="
echo "Exit code: $EXIT_CODE"
echo "=========================================="

exit $EXIT_CODE
"""

    # 스크립트 파일 저장
    with open(script_path, 'w') as f:
        f.write(script_content)

    # 실행 권한 부여
    os.chmod(script_path, 0o755)

    logger.info(f"✓ 배치 스크립트 생성: {script_path}")
    return str(script_path)


def run_local_scan(script_path: str) -> bool:
    """
    로컬에서 배치 스크립트 실행

    Args:
        script_path: 배치 스크립트 경로

    Returns:
        bool: 성공 여부
    """
    try:
        logger.info(f"로컬 Maya 검사 시작: {script_path}")

        # 배치 스크립트 실행
        result = subprocess.run(
            [script_path],
            capture_output=True,
            text=True
        )

        # 출력 표시
        print("\n" + "=" * 80)
        print("Maya Scan 실행 결과")
        print("=" * 80)
        print(result.stdout)
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        print("=" * 80)

        if result.returncode == 0:
            logger.info("✓ 로컬 Maya 검사 완료")
            return True
        else:
            logger.error(f"✗ 로컬 Maya 검사 실패 (exit code: {result.returncode})")
            return False

    except Exception as e:
        logger.error(f"✗ 로컬 실행 중 오류: {e}")
        return False


def process_xproxy_local(
    xproxy_path: str,
    scan_mode: str = "win",
    project: str = "TPM2"
) -> bool:
    """
    X_Proxy 파일 로컬 처리 (백업 + 검사)

    Args:
        xproxy_path: X_Proxy 파일 경로
        scan_mode: 스캔 모드
        project: 프로젝트 이름

    Returns:
        bool: 성공 여부
    """
    logger.info(f"X_Proxy 로컬 처리 시작: {xproxy_path}")

    # 1. 백업 경로 생성
    backup_path = convert_xproxy_to_backup(xproxy_path)
    logger.info(f"백업 경로: {backup_path}")

    # 2. 파일 백업
    if not backup_file(xproxy_path, backup_path):
        return False

    # 3. 로컬 배치 스크립트 생성
    script_path = create_local_batch_script(xproxy_path, scan_mode, project)
    if not script_path:
        return False

    # 4. 로컬 실행
    success = run_local_scan(script_path)

    if success:
        logger.info(f"✓ X_Proxy 로컬 처리 완료: {xproxy_path}")
    else:
        logger.error(f"✗ X_Proxy 로컬 처리 실패: {xproxy_path}")

    return success


def process_xproxy_renderfarm(
    xproxy_paths: List[str],
    scan_mode: str = "win",
    priority: int = 100,
    date_ftp_map: dict = None,
    print_alf: bool = False,
    dry_run: bool = False
) -> Optional[str]:
    """
    X_Proxy 파일 렌더팜 처리 (백업 + Tractor 제출)

    Args:
        xproxy_paths: X_Proxy 파일 경로 리스트
        scan_mode: 스캔 모드
        priority: Job 우선순위
        date_ftp_map: 씬 파일별 FTP 날짜 매핑 딕셔너리 (예: {scene_file: '251107'})
        print_alf: Alf 스크립트 출력 여부
        dry_run: DRY RUN 모드

    Returns:
        Optional[str]: Job ID 또는 None
    """
    from src.services.tractor_submit import submit_maya_scan_job

    logger.info(f"X_Proxy 렌더팜 처리 시작: {len(xproxy_paths)}개 파일")

    # 1. 각 파일 백업
    for xproxy_path in xproxy_paths:
        backup_path = convert_xproxy_to_backup(xproxy_path)
        if not backup_file(xproxy_path, backup_path):
            logger.error(f"백업 실패: {xproxy_path}")
            return None

    # 2. Tractor 제출 (X_Proxy 작업이므로 x_proxy=True, SHOW=TPM2 환경 변수 추가)
    job_id = submit_maya_scan_job(
        scene_files=xproxy_paths,  # 원본 경로로 제출 (in-place 수정)
        scan_mode=scan_mode,
        priority=priority,
        custom_env={'x_proxy': 'True', 'SHOW': 'TPM2'},  # X_Proxy + SHOW 환경 변수
        scene_date_map=date_ftp_map,  # FTP 날짜 매핑 전달
        print_alf=print_alf,
        dry_run=dry_run
    )

    if job_id:
        logger.info(f"✓ Tractor Job 제출 완료: {job_id}")
    else:
        logger.error("✗ Tractor Job 제출 실패")

    return job_id


# ----------------------------------------------------------
# 테스트 코드
# ----------------------------------------------------------
if __name__ == "__main__":
    # 로깅 설정
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s"
    )

    print("=" * 80)
    print("X_Proxy Processor 테스트")
    print("=" * 80)

    # 테스트 파일
    test_xproxy_path = "/show/TPM2/X_proxy/p46_tpmovie/master/ch/tp_c0082ma_e200_kite/tp_c0082ma_e200_kite_set.mb"

    print("\n1. 경로 변환 테스트:")
    print("-" * 80)
    backup_path = convert_xproxy_to_backup(test_xproxy_path)
    print(f"X_Proxy: {test_xproxy_path}")
    print(f"Backup:  {backup_path}")

    print("\n2. 로컬 배치 스크립트 생성 테스트:")
    print("-" * 80)
    script_path = create_local_batch_script(test_xproxy_path, "win", "TPM2")
    if script_path:
        print(f"✓ 스크립트 생성: {script_path}")
        print("\n스크립트 내용:")
        with open(script_path, 'r') as f:
            print(f.read())

    print("\n" + "=" * 80)
    print("테스트 완료")
    print("=" * 80)
