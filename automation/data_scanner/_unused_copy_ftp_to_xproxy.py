#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
1차 복사: FTP → X_proxy
크론으로 자동 실행되어 FTP 데이터를 X_proxy로 전체 복사 (mb 포함)

사용법:
    python3 copy_ftp_to_xproxy.py              # dry-run (명령어만 출력)
    python3 copy_ftp_to_xproxy.py --execute    # 실제 복사 실행
    python3 copy_ftp_to_xproxy.py --date 251126  # 특정 날짜만 복사
"""

import os
import json
import subprocess
import argparse
from datetime import datetime
from typing import List, Dict, Tuple, Optional


# 경로 설정
FTP_ROOT = "/show/TPM2/management/data/ftp/X/p46_tpmovie"
XPROXY_ROOT = "/show/TPM2/X_proxy/p46_tpmovie/master"
INVALID_JSON_PATH = os.path.join(FTP_ROOT, ".invalid_structure.json")

# 허용된 폴더
VALID_ROOT_FOLDERS = ['ch', 'bg', 'cam', 'pr', 'master']
ASSET_TYPES = ['ch', 'bg', 'cam', 'pr']

# 공용 폴더 (bg 타입에 위치)
COMMON_FOLDERS = ['Models', 'forest_proxy', 'town_proxy', 'Landscape', 'sea_plant']


def load_invalid_items() -> List[str]:
    """비정상 폴더 목록 로드"""
    invalid_paths = []

    if os.path.exists(INVALID_JSON_PATH):
        try:
            with open(INVALID_JSON_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                for item in data.get("invalid_items", []):
                    invalid_paths.append(item.get("invalid_path", ""))
        except:
            pass

    return invalid_paths


def get_date_directories() -> List[str]:
    """날짜 폴더 목록 가져오기"""
    date_dirs = []

    try:
        import re
        for item in os.listdir(FTP_ROOT):
            item_path = os.path.join(FTP_ROOT, item)
            # 6자리 숫자 형식 (YYMMDD) 또는 YYMMDD_N 형식
            if os.path.isdir(item_path) and re.match(r'^\d{6}(_\d+)?$', item):
                date_dirs.append(item)
    except Exception as e:
        print(f"⚠ 날짜 폴더 검색 실패: {e}")

    return sorted(date_dirs)


def build_rsync_command(src: str, dst: str) -> str:
    """rsync 명령어 생성 (전체 복사, mb 포함, --ignore-times: 강제 덮어쓰기)"""
    return f"rsync -av --ignore-times '{src}/' '{dst}/'"


def get_assets_to_copy(date: str, invalid_paths: List[str]) -> List[Dict]:
    """복사할 에셋 목록 생성"""
    assets = []
    date_path = os.path.join(FTP_ROOT, date)

    if not os.path.exists(date_path):
        return assets

    # 패턴 1: {DATE}/{TYPE}/{ASSET}
    for asset_type in ASSET_TYPES:
        type_path = os.path.join(date_path, asset_type)
        if os.path.exists(type_path):
            _scan_type_folder(type_path, asset_type, date, assets, invalid_paths)

    # 패턴 2: {DATE}/master/{TYPE}/{ASSET}
    master_path = os.path.join(date_path, "master")
    if os.path.exists(master_path):
        for asset_type in ASSET_TYPES:
            type_path = os.path.join(master_path, asset_type)
            if os.path.exists(type_path):
                _scan_type_folder(type_path, asset_type, date, assets, invalid_paths)

    return assets


def _scan_type_folder(type_path: str, asset_type: str, date: str,
                      assets: List[Dict], invalid_paths: List[str]):
    """타입 폴더 내 에셋 스캔"""
    try:
        for item in os.listdir(type_path):
            item_path = os.path.join(type_path, item)

            if not os.path.isdir(item_path):
                continue

            # 비정상 경로 스킵
            if item_path in invalid_paths:
                print(f"  ⊘ 스킵 (비정상 구조): {item_path}")
                continue

            # 공용 폴더 또는 일반 에셋
            is_common = item in COMMON_FOLDERS

            assets.append({
                "name": item,
                "type": asset_type,
                "date": date,
                "src_path": item_path,
                "dst_path": os.path.join(XPROXY_ROOT, asset_type, item),
                "is_common": is_common
            })
    except Exception as e:
        print(f"⚠ {type_path} 스캔 실패: {e}")


def execute_copy(assets: List[Dict], dry_run: bool = True) -> Tuple[int, int]:
    """복사 실행"""
    success_count = 0
    fail_count = 0
    commands = []

    print(f"\n{'='*70}")
    print(f"📦 FTP → X_proxy 복사 시작")
    print(f"   총 {len(assets)}개 에셋")
    print(f"   Dry Run: {dry_run}")
    print(f"{'='*70}\n")

    for asset in assets:
        src = asset["src_path"]
        dst = asset["dst_path"]

        cmd = build_rsync_command(src, dst)
        commands.append(cmd)

        common_tag = " (공용폴더)" if asset["is_common"] else ""
        print(f"📁 {asset['date']}/{asset['type']}/{asset['name']}{common_tag}")
        print(f"   FROM: {src}")
        print(f"   TO:   {dst}")
        print(f"   CMD:  {cmd}")

        if not dry_run:
            # ============================================
            # 실제 복사 실행 (주석 처리됨)
            # ============================================
            # try:
            #     os.makedirs(os.path.dirname(dst), exist_ok=True)
            #     result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            #     if result.returncode == 0:
            #         print(f"   ✅ 복사 완료")
            #         success_count += 1
            #     else:
            #         print(f"   ❌ 복사 실패: {result.stderr}")
            #         fail_count += 1
            # except Exception as e:
            #     print(f"   ❌ 복사 실패: {e}")
            #     fail_count += 1
            # ============================================
            print(f"   ⚠ 실제 복사 비활성화 (주석 처리됨)")
            success_count += 1
        else:
            success_count += 1

        print()

    print(f"{'='*70}")
    print(f"✅ 복사 명령어 생성 완료")
    print(f"   성공: {success_count}개")
    print(f"   실패: {fail_count}개")
    print(f"{'='*70}\n")

    return success_count, fail_count


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(description="FTP → X_proxy 복사 스크립트")
    parser.add_argument("--execute", action="store_true",
                        help="실제 복사 실행 (기본: dry-run)")
    parser.add_argument("--date", type=str,
                        help="특정 날짜만 복사 (예: 251126)")
    parser.add_argument("--quiet", action="store_true",
                        help="간단한 출력만 표시")

    args = parser.parse_args()

    print("="*70)
    print("FTP → X_proxy 복사 스크립트")
    print(f"실행 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)

    # 비정상 폴더 목록 로드
    invalid_paths = load_invalid_items()
    if invalid_paths:
        print(f"\n⚠ 비정상 폴더 {len(invalid_paths)}개 감지됨 (복사 제외)")

    # 날짜 폴더 목록
    if args.date:
        date_dirs = [args.date]
    else:
        date_dirs = get_date_directories()

    print(f"\n📅 복사 대상 날짜: {len(date_dirs)}개")
    if not args.quiet:
        for d in date_dirs:
            print(f"   - {d}")

    # 에셋 목록 수집
    all_assets = []
    for date in date_dirs:
        assets = get_assets_to_copy(date, invalid_paths)
        all_assets.extend(assets)

    if not all_assets:
        print("\n⚠ 복사할 에셋이 없습니다.")
        return

    # 복사 실행
    dry_run = not args.execute
    success, fail = execute_copy(all_assets, dry_run=dry_run)

    if dry_run:
        print("💡 실제 복사를 실행하려면 --execute 옵션을 추가하세요.")


if __name__ == "__main__":
    main()
