#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
X_Master 복사 서비스
FTP → X (mb 제외) + X_proxy → X (mb만)
공용 폴더 (Models, forest_proxy, town_proxy)는 전체 복사
"""

import os
import subprocess
from typing import Tuple, List, Optional, Callable
import shutil


# 공용 폴더 목록 (mb 제외 없이 전체 복사)
COMMON_FOLDERS = ["Models", "forest_proxy", "town_proxy", "Landscape", "sea_plant"]


def is_common_folder(asset_name: str) -> bool:
    """공용 폴더 여부 확인"""
    return asset_name in COMMON_FOLDERS


def get_asset_type_from_name(asset_name: str) -> str:
    """에셋 이름에서 타입 추론"""
    if asset_name.startswith("tp_b"):
        return "bg"
    elif asset_name.startswith("tp_c"):
        return "ch"
    elif asset_name.startswith("tp_p"):
        return "pr"
    elif asset_name.startswith("mastercam"):
        return "cam"
    else:
        return "bg"  # 공용 폴더는 기본 bg


def normalize_asset_type(asset_type: str, asset_name: str) -> str:
    """
    ShotGrid asset_type을 실제 폴더 구조에 맞게 변환

    - env → bg (ShotGrid는 env, 실제 폴더는 bg)
    - cha → ch
    - prop → pr
    - 에셋 이름에서 추론 가능하면 이름 기반 타입 우선
    """
    # 에셋 이름에서 타입 추론 (가장 정확함)
    if asset_name.startswith("tp_"):
        return get_asset_type_from_name(asset_name)

    # ShotGrid 타입 매핑
    type_mapping = {
        "env": "bg",
        "cha": "ch",
        "prop": "pr",
        "character": "ch",
        "environment": "bg",
    }

    normalized = type_mapping.get(asset_type.lower(), asset_type.lower())
    return normalized


def find_ftp_asset_path(ftp_date: str, scene_description: str, asset_type: str) -> Optional[str]:
    """
    FTP에서 에셋 경로 찾기
    여러 패턴 지원: [DATE]/[TYPE]/[ASSET], [DATE]/master/[TYPE]/[ASSET], [DATE]/[ASSET]
    """
    base_path = f"/show/TPM2/management/data/ftp/X/p46_tpmovie/{ftp_date}"

    if not os.path.exists(base_path):
        print(f"  ⚠ FTP 날짜 폴더 없음: {base_path}")
        return None

    # 패턴 1: [DATE]/[TYPE]/[ASSET]
    path1 = f"{base_path}/{asset_type}/{scene_description}"
    if os.path.exists(path1):
        return path1

    # 패턴 2: [DATE]/master/[TYPE]/[ASSET]
    path2 = f"{base_path}/master/{asset_type}/{scene_description}"
    if os.path.exists(path2):
        return path2

    # 패턴 3: [DATE]/[ASSET] (타입 폴더 없음)
    path3 = f"{base_path}/{scene_description}"
    if os.path.exists(path3):
        return path3

    # 패턴 4: bg_proxy 하위 (공용 폴더)
    path4 = f"{base_path}/bg_proxy/{scene_description}"
    if os.path.exists(path4):
        return path4

    print(f"  ⚠ FTP에서 에셋 경로를 찾을 수 없음: {scene_description}")
    return None


def has_non_mb_files(folder_path: str) -> bool:
    """폴더에 mb 외의 파일이 있는지 확인"""
    if not os.path.exists(folder_path):
        return False

    for root, dirs, files in os.walk(folder_path):
        for f in files:
            if not f.endswith('.mb'):
                return True
    return False


def build_rsync_command(src: str, dst: str, exclude_mb: bool = True) -> str:
    """rsync 명령어 생성 (--ignore-times: 강제 덮어쓰기)"""
    if exclude_mb:
        return f"rsync -av --ignore-times --exclude='*.mb' '{src}/' '{dst}/'"
    else:
        return f"rsync -av --ignore-times '{src}/' '{dst}/'"


def build_rsync_mb_only_command(src: str, dst: str) -> str:
    """rsync 명령어 생성 (mb 파일만, --ignore-times: 강제 덮어쓰기)"""
    return f"rsync -av --ignore-times --include='*.mb' --include='*/' --exclude='*' '{src}/' '{dst}/'"


def execute_xmaster_copy(
    scene_description: str,
    asset_type: str,
    ftp_date: str,
    dry_run: bool = True
) -> Tuple[bool, List[str]]:
    """
    X_Master 복사 실행

    Args:
        scene_description: 에셋 이름 (예: tp_c0078ma_e200_romi_daily)
        asset_type: 에셋 타입 (bg, ch, pr)
        ftp_date: FTP 날짜 (예: 251126)
        dry_run: True면 명령어만 출력, False면 실제 실행

    Returns:
        (성공여부, 실행된 명령어 목록)
    """
    commands = []

    # 타입 정규화 (env → bg, cha → ch 등)
    original_type = asset_type
    asset_type = normalize_asset_type(asset_type, scene_description)

    print(f"\n{'='*70}")
    print(f"📋 X_Master 복사 시작")
    print(f"  Asset: {scene_description}")
    print(f"  Type: {asset_type}" + (f" (원본: {original_type})" if original_type != asset_type else ""))
    print(f"  FTP Date: {ftp_date}")
    print(f"  Dry Run: {dry_run}")
    print(f"{'='*70}")

    # 경로 설정
    x_master_path = f"/show/TPM2/X/p46_tpmovie/master/{asset_type}/{scene_description}"
    x_proxy_path = f"/show/TPM2/X_proxy/p46_tpmovie/master/{asset_type}/{scene_description}"

    # FTP 경로 찾기
    ftp_path = find_ftp_asset_path(ftp_date, scene_description, asset_type)

    # 공용 폴더 여부 확인
    is_common = is_common_folder(scene_description)

    print(f"\n📂 경로 정보:")
    print(f"  FTP Path: {ftp_path or 'NOT FOUND'}")
    print(f"  X_Proxy Path: {x_proxy_path}")
    print(f"  X_Master Path: {x_master_path}")
    print(f"  공용 폴더: {'예' if is_common else '아니오'}")

    # Step 1: FTP → X_Master 복사
    if ftp_path and os.path.exists(ftp_path):
        print(f"\n📦 Step 1: FTP → X_Master")

        if is_common:
            # 공용 폴더: mb 포함 전체 복사
            cmd = build_rsync_command(ftp_path, x_master_path, exclude_mb=False)
            print(f"  (공용 폴더 - mb 포함 전체 복사)")
            print(f"  명령어: {cmd}")
            commands.append(cmd)

            if not dry_run:
                # 실제 복사 실행
                os.makedirs(os.path.dirname(x_master_path), exist_ok=True)
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                if result.returncode != 0:
                    print(f"  ⚠ 복사 실패: {result.stderr}")
                else:
                    print(f"  ✅ 복사 완료")
        else:
            # 일반 에셋: mb 외의 파일이 있는지 확인
            if has_non_mb_files(ftp_path):
                cmd = build_rsync_command(ftp_path, x_master_path, exclude_mb=True)
                print(f"  (일반 에셋 - mb 제외)")
                print(f"  명령어: {cmd}")
                commands.append(cmd)

                if not dry_run:
                    # 실제 복사 실행
                    os.makedirs(os.path.dirname(x_master_path), exist_ok=True)
                    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                    if result.returncode != 0:
                        print(f"  ⚠ 복사 실패: {result.stderr}")
                    else:
                        print(f"  ✅ 복사 완료")
            else:
                print(f"  (SKIP - FTP에 mb 파일만 존재, 복사할 파일 없음)")
    else:
        print(f"\n📦 Step 1: FTP → X_Master (SKIP - FTP 경로 없음)")

    # Step 2: X_Proxy → X_Master (mb 파일만) - 공용 폴더 제외
    if not is_common:
        print(f"\n📦 Step 2: X_Proxy → X_Master (mb 파일만)")

        if os.path.exists(x_proxy_path):
            cmd = build_rsync_mb_only_command(x_proxy_path, x_master_path)
            print(f"  명령어: {cmd}")
            commands.append(cmd)

            if not dry_run:
                # 실제 복사 실행
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                if result.returncode != 0:
                    print(f"  ⚠ 복사 실패: {result.stderr}")
                else:
                    print(f"  ✅ 복사 완료")
        else:
            print(f"  ⚠ X_Proxy 경로 없음: {x_proxy_path}")
    else:
        print(f"\n📦 Step 2: X_Proxy → X_Master (SKIP - 공용 폴더)")

    print(f"\n{'='*70}")
    print(f"✅ 복사 명령어 생성 완료 (총 {len(commands)}개)")
    for i, cmd in enumerate(commands, 1):
        print(f"  [{i}] {cmd}")
    print(f"{'='*70}\n")

    return True, commands


def execute_xmaster_copy_batch(
    assets: List[dict],
    dry_run: bool = True
) -> Tuple[int, int, List[str]]:
    """
    여러 에셋 일괄 복사

    Args:
        assets: [{"scene_description": "...", "asset_type": "...", "ftp_date": "..."}]
        dry_run: True면 명령어만 출력

    Returns:
        (성공 수, 실패 수, 전체 명령어 목록)
    """
    success_count = 0
    fail_count = 0
    all_commands = []

    for asset in assets:
        success, commands = execute_xmaster_copy(
            scene_description=asset["scene_description"],
            asset_type=asset["asset_type"],
            ftp_date=asset["ftp_date"],
            dry_run=dry_run
        )

        if success:
            success_count += 1
            all_commands.extend(commands)
        else:
            fail_count += 1

    return success_count, fail_count, all_commands


def get_file_list(src_path: str, exclude_mb: bool = False, mb_only: bool = False) -> List[str]:
    """
    복사할 파일 목록 가져오기

    Args:
        src_path: 소스 경로
        exclude_mb: True면 .mb 파일 제외
        mb_only: True면 .mb 파일만 포함

    Returns:
        파일 경로 목록 (상대 경로)
    """
    files = []
    if not os.path.exists(src_path):
        return files

    for root, dirs, filenames in os.walk(src_path):
        for filename in filenames:
            if exclude_mb and filename.endswith('.mb'):
                continue
            if mb_only and not filename.endswith('.mb'):
                continue

            rel_path = os.path.relpath(os.path.join(root, filename), src_path)
            files.append(rel_path)

    return files


def execute_xmaster_copy_with_progress(
    scene_description: str,
    asset_type: str,
    ftp_date: str,
    progress_callback: Optional[Callable[[int, int, str], None]] = None
) -> Tuple[bool, List[str]]:
    """
    X_Master 복사 실행 (프로그레스 콜백 지원)

    Args:
        scene_description: 에셋 이름
        asset_type: 에셋 타입
        ftp_date: FTP 날짜
        progress_callback: 진행률 콜백 (current, total, filename)

    Returns:
        (성공여부, 복사된 파일 목록)
    """
    copied_files = []

    # 타입 정규화
    original_type = asset_type
    asset_type = normalize_asset_type(asset_type, scene_description)

    print(f"\n{'='*70}")
    print(f"📋 X_Master 복사 시작 (프로그레스 모드)")
    print(f"  Asset: {scene_description}")
    print(f"  Type: {asset_type}" + (f" (원본: {original_type})" if original_type != asset_type else ""))
    print(f"  FTP Date: {ftp_date}")
    print(f"{'='*70}")

    # 경로 설정
    x_master_path = f"/show/TPM2/X/p46_tpmovie/master/{asset_type}/{scene_description}"
    x_proxy_path = f"/show/TPM2/X_proxy/p46_tpmovie/master/{asset_type}/{scene_description}"
    ftp_path = find_ftp_asset_path(ftp_date, scene_description, asset_type)

    is_common = is_common_folder(scene_description)

    print(f"\n📂 경로 정보:")
    print(f"  FTP Path: {ftp_path or 'NOT FOUND'}")
    print(f"  X_Proxy Path: {x_proxy_path}")
    print(f"  X_Master Path: {x_master_path}")
    print(f"  공용 폴더: {'예' if is_common else '아니오'}")

    # 복사할 파일 목록 수집
    all_files = []

    # Step 1: FTP 파일 목록
    if ftp_path and os.path.exists(ftp_path):
        if is_common:
            ftp_files = get_file_list(ftp_path, exclude_mb=False)
        else:
            ftp_files = get_file_list(ftp_path, exclude_mb=True)
        all_files.extend([("ftp", f, ftp_path) for f in ftp_files])
        print(f"\n📦 Step 1: FTP 파일 {len(ftp_files)}개")

    # Step 2: X_Proxy mb 파일 목록 (공용 폴더 제외)
    if not is_common and os.path.exists(x_proxy_path):
        proxy_mb_files = get_file_list(x_proxy_path, mb_only=True)
        all_files.extend([("proxy", f, x_proxy_path) for f in proxy_mb_files])
        print(f"📦 Step 2: X_Proxy mb 파일 {len(proxy_mb_files)}개")

    total_files = len(all_files)
    print(f"\n📊 총 복사할 파일: {total_files}개")

    if total_files == 0:
        print("⚠ 복사할 파일이 없습니다")
        if progress_callback:
            progress_callback(0, 0, "")
        return True, []

    # 대상 디렉토리 생성
    os.makedirs(x_master_path, exist_ok=True)

    # 파일 복사 실행
    for idx, (source_type, rel_path, src_base) in enumerate(all_files, 1):
        src_file = os.path.join(src_base, rel_path)
        dst_file = os.path.join(x_master_path, rel_path)

        # 진행률 콜백 호출
        if progress_callback:
            progress_callback(idx, total_files, os.path.basename(rel_path))

        try:
            # 대상 디렉토리 생성
            os.makedirs(os.path.dirname(dst_file), exist_ok=True)

            # 파일 복사
            shutil.copy2(src_file, dst_file)
            copied_files.append(rel_path)

            if idx % 10 == 0 or idx == total_files:
                print(f"  [{idx}/{total_files}] 복사 중...")

        except Exception as e:
            print(f"  ⚠ 복사 실패: {rel_path} - {e}")

    print(f"\n{'='*70}")
    print(f"✅ 복사 완료: {len(copied_files)}/{total_files} 파일")
    print(f"{'='*70}\n")

    return True, copied_files


# 테스트용
if __name__ == "__main__":
    # 테스트 실행
    print("=== X_Master 복사 서비스 테스트 ===\n")

    # 일반 에셋 테스트
    execute_xmaster_copy(
        scene_description="tp_c0078ma_e200_romi_daily",
        asset_type="ch",
        ftp_date="251125",
        dry_run=True
    )

    # 공용 폴더 테스트
    execute_xmaster_copy(
        scene_description="Models",
        asset_type="bg",
        ftp_date="251120",
        dry_run=True
    )
