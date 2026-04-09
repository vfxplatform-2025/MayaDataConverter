#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tractor Helper
체크박스 선택 항목 → Tractor 제출 헬퍼 함수
"""

import os
import logging
from typing import List, Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


def convert_ftp_to_xproxy(ftp_path: str, target: str = "x_proxy") -> str:
    """
    FTP 경로를 X_Proxy 또는 X_Master 경로로 변환

    Args:
        ftp_path: FTP 경로
            예: /show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb
        target: "x_proxy" 또는 "x_master"

    Returns:
        str: 변환된 경로
            x_proxy: /show/TPM2/X_proxy/p46_tpmovie/master/bg/bg001.mb
            x_master: /show/TPM2/X_master/p46_tpmovie/master/bg/bg001.mb
    """
    # FTP 경로 패턴: /show/TPM2/management/data/ftp/X/p46_tpmovie/YYMMDD/type/file
    ftp_base = "/show/TPM2/management/data/ftp/X/p46_tpmovie"

    if not ftp_path.startswith(ftp_base):
        logger.warning(f"FTP 경로 형식이 아닙니다: {ftp_path}")
        return ftp_path

    # FTP 경로에서 상대 경로 추출
    # /show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb
    # → 251103/bg/bg001.mb
    relative_path = ftp_path.replace(ftp_base, "").lstrip('/')

    # 날짜 폴더 제거 (251103/bg/bg001.mb → bg/bg001.mb)
    parts = relative_path.split('/')
    if len(parts) >= 3:
        # 첫 번째 부분이 날짜 (YYMMDD 형식)
        type_and_file = '/'.join(parts[1:])
    else:
        type_and_file = relative_path

    # 대상 경로 결정
    if target == "x_proxy":
        dest_base = "/show/TPM2/X_proxy/p46_tpmovie/master"
    elif target == "x_master":
        dest_base = "/show/TPM2/X_master/p46_tpmovie/master"
    else:
        logger.error(f"알 수 없는 target: {target}")
        return ftp_path

    # 최종 경로 생성
    dest_path = os.path.join(dest_base, type_and_file)
    return dest_path.replace("//", "/")


def get_scene_files_from_assets(
    assets: List[Dict],
    target: str = "x_proxy"
) -> List[str]:
    """
    선택된 Asset 리스트에서 씬 파일 경로 추출 및 변환

    Args:
        assets: Asset 정보 딕셔너리 리스트
            [
                {
                    'asset': 'bg001',
                    'ftp_date': '251103',
                    'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb'
                },
                ...
            ]
        target: "x_proxy" 또는 "x_master"

    Returns:
        List[str]: 변환된 씬 파일 경로 리스트
    """
    scene_files = []

    for asset in assets:
        ftp_path = asset.get('scene_path')
        if not ftp_path:
            logger.warning(f"씬 파일 경로가 없습니다: {asset.get('asset')}")
            continue

        # FTP → X_Proxy/X_Master 경로 변환
        converted_path = convert_ftp_to_xproxy(ftp_path, target)
        scene_files.append(converted_path)
        logger.info(f"경로 변환: {ftp_path} → {converted_path}")

    return scene_files


def submit_to_tractor(
    assets: List[Dict],
    target: str = "x_proxy",
    priority: int = 100,
    print_alf: bool = True,
    dry_run: bool = True
) -> Optional[str]:
    """
    선택된 Asset들을 Tractor 렌더팜에 제출

    Args:
        assets: Asset 정보 딕셔너리 리스트
        target: "x_proxy" 또는 "x_master"
        priority: Job 우선순위 (0~999)
        print_alf: Alf 스크립트 출력 여부
        dry_run: True이면 실제 제출 안함

    Returns:
        Optional[str]: Job ID 또는 None
    """
    from src.services.tractor_submit import submit_maya_scan_job

    # 씬 파일 경로 변환
    scene_files = get_scene_files_from_assets(assets, target)

    if not scene_files:
        logger.error("제출할 씬 파일이 없습니다.")
        return None

    logger.info(f"총 {len(scene_files)}개 씬 파일 Tractor 제출 준비")
    logger.info(f"Target: {target}, Priority: {priority}, Dry Run: {dry_run}")

    # Tractor 제출
    job_id = submit_maya_scan_job(
        scene_files=scene_files,
        scan_mode="win",
        priority=priority,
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
    print("Tractor Helper 테스트")
    print("=" * 80)

    # 테스트 데이터
    test_assets = [
        {
            'asset': 'bg001',
            'ftp_date': '251103',
            'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb'
        },
        {
            'asset': 'ch001',
            'ftp_date': '251106',
            'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251106/ch/ch001.mb'
        }
    ]

    print("\n1. X_Proxy 경로 변환 테스트:")
    print("-" * 80)
    for asset in test_assets:
        ftp_path = asset['scene_path']
        x_proxy_path = convert_ftp_to_xproxy(ftp_path, "x_proxy")
        print(f"FTP:     {ftp_path}")
        print(f"X_Proxy: {x_proxy_path}\n")

    print("\n2. X_Master 경로 변환 테스트:")
    print("-" * 80)
    for asset in test_assets:
        ftp_path = asset['scene_path']
        x_master_path = convert_ftp_to_xproxy(ftp_path, "x_master")
        print(f"FTP:      {ftp_path}")
        print(f"X_Master: {x_master_path}\n")

    print("\n3. Tractor 제출 테스트 (DRY RUN):")
    print("-" * 80)
    job_id = submit_to_tractor(
        assets=test_assets,
        target="x_proxy",
        priority=150,
        print_alf=True,
        dry_run=True
    )

    if job_id:
        print(f"\n✓ 테스트 완료: {job_id}")
    else:
        print("\n✗ 테스트 실패")

    print("=" * 80)
