#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ShotGrid FTP 날짜 일괄 업데이트 스크립트
.asset_distribution.json 데이터를 읽어서 각 에셋의 최신 FTP 날짜를 ShotGrid에 업데이트
"""

import os
import sys
import json

# ShotGrid API
try:
    import shotgun_api3
except ImportError:
    print("ERROR: shotgun_api3 모듈이 필요합니다")
    sys.exit(1)

# 경로 설정
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
CONFIG_PATH = os.path.join(PROJECT_ROOT, "config", "config.json")
FTP_ROOT = "/show/TPM2/management/data/ftp/X/p46_tpmovie"
DISTRIBUTION_JSON = os.path.join(FTP_ROOT, ".asset_distribution.json")

# 공용 폴더 (스킵)
COMMON_FOLDERS = ['Models', 'forest_proxy', 'town_proxy', 'Landscape', 'sea_plant']


def load_config():
    """설정 파일 로드"""
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def get_shotgun_connection():
    """ShotGrid 연결"""
    config = load_config()
    sg_config = config.get('shotgun', {})
    network_config = config.get('network', {})

    site = sg_config.get('site', '')
    script_name = sg_config.get('script_name', '')
    api_key = sg_config.get('api_key', '')
    proxy = network_config.get('proxy', '')

    if not all([site, script_name, api_key]):
        print("ERROR: ShotGrid 설정이 config.json에 없습니다")
        return None

    try:
        sg = shotgun_api3.Shotgun(
            site,
            script_name=script_name,
            api_key=api_key,
            http_proxy=proxy if proxy else None
        )
        return sg
    except Exception as e:
        print(f"ERROR: ShotGrid 연결 실패: {e}")
        return None


def load_distribution_data():
    """배포 데이터 로드"""
    if not os.path.exists(DISTRIBUTION_JSON):
        print(f"ERROR: {DISTRIBUTION_JSON} 파일이 없습니다")
        return None

    with open(DISTRIBUTION_JSON, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_latest_date(distributions):
    """배포 목록에서 가장 최신 날짜 반환"""
    if not distributions:
        return None
    dates = [d['date'] for d in distributions]
    return max(dates)  # YYMMDD 형식이라 문자열 비교로 최신 날짜 찾기


def main():
    print("=" * 60)
    print("ShotGrid FTP 날짜 일괄 업데이트")
    print("=" * 60)

    # 1. 배포 데이터 로드
    data = load_distribution_data()
    if not data:
        return

    assets = data.get('assets', [])
    print(f"📦 총 {len(assets)}개 에셋 발견")

    # 2. ShotGrid 연결
    sg = get_shotgun_connection()
    if not sg:
        return

    config = load_config()
    project_id = config.get('shotgun', {}).get('project_id', 0)
    if not project_id:
        print("ERROR: project_id가 config.json에 없습니다")
        return

    project = {"type": "Project", "id": project_id}

    # 3. 각 에셋 업데이트
    updated = 0
    skipped = 0
    not_found = 0

    for asset in assets:
        asset_name = asset.get('asset_name', '')

        # 공용 폴더 스킵
        if asset_name in COMMON_FOLDERS:
            print(f"  ⊘ 공용 폴더 스킵: {asset_name}")
            skipped += 1
            continue

        # 최신 날짜 찾기
        latest_date = get_latest_date(asset.get('distributions', []))
        if not latest_date:
            continue

        # ShotGrid에서 에셋 찾기
        try:
            sg_asset = sg.find_one(
                "Asset",
                [
                    ["project", "is", project],
                    ["sg_asset_scene_description", "is", asset_name]
                ],
                ["id", "code", "sg_vtool_ftp_latest_date"]
            )

            if not sg_asset:
                print(f"  ⚠ ShotGrid에서 찾을 수 없음: {asset_name}")
                not_found += 1
                continue

            # 이미 같은 날짜면 스킵
            current_date = sg_asset.get('sg_vtool_ftp_latest_date', '')
            if current_date == latest_date:
                print(f"  - 이미 최신: {sg_asset['code']} ({latest_date})")
                skipped += 1
                continue

            # 업데이트
            sg.update("Asset", sg_asset["id"], {
                "sg_vtool_ftp_latest_date": latest_date,
                "sg_vtool_status_list": "new"
            })

            print(f"  ✓ 업데이트: {sg_asset['code']} → {latest_date}")
            updated += 1

        except Exception as e:
            print(f"  ❌ 실패 ({asset_name}): {e}")

    # 4. 결과 출력
    print("")
    print("=" * 60)
    print(f"📊 결과: 업데이트 {updated}개 / 스킵 {skipped}개 / 찾을수없음 {not_found}개")
    print("=" * 60)


if __name__ == "__main__":
    main()
