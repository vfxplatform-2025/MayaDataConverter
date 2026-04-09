#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FTP Asset Distribution Report Generator
- 당일 새로 들어온 데이터 리포트
- 전체 배포 현황 리포트

사용법:
    python3 display_ftp_report.py              # 콘솔 출력
    python3 display_ftp_report.py --save       # 파일 저장
    python3 display_ftp_report.py --date 251126  # 특정 날짜 리포트
"""

import os
import json
import argparse
from datetime import datetime

# 경로 설정
FTP_ROOT = "/show/TPM2/management/data/ftp/X/p46_tpmovie"
DISTRIBUTION_JSON = os.path.join(FTP_ROOT, ".asset_distribution.json")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def load_distribution_data():
    """배포 현황 JSON 로드"""
    if not os.path.exists(DISTRIBUTION_JSON):
        print(f"⚠ 배포 현황 파일이 없습니다: {DISTRIBUTION_JSON}")
        return None

    with open(DISTRIBUTION_JSON, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_date_index(date: str):
    """특정 날짜의 .asset_index.json 로드"""
    json_path = os.path.join(FTP_ROOT, date, ".asset_index.json")
    if not os.path.exists(json_path):
        return None

    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_today_date():
    """오늘 날짜를 YYMMDD 형식으로"""
    return datetime.now().strftime('%y%m%d')


def get_latest_dates(n=3):
    """최근 N개 날짜 폴더 가져오기"""
    import re
    dates = []
    for item in os.listdir(FTP_ROOT):
        item_path = os.path.join(FTP_ROOT, item)
        if os.path.isdir(item_path) and re.match(r'^\d{6}(_\d+)?$', item):
            dates.append(item)
    return sorted(dates, reverse=True)[:n]


def generate_daily_report(date: str) -> str:
    """당일 데이터 리포트 생성"""
    lines = []
    data = load_date_index(date)

    if not data:
        lines.append(f"⚠ {date} 날짜 데이터가 없습니다.")
        return "\n".join(lines)

    assets = data.get('assets', [])
    common_folders = data.get('common_folders', [])

    lines.append('=' * 100)
    lines.append(f'📅 [{date}] 신규 데이터 리포트'.center(100))
    lines.append('=' * 100)
    lines.append(f'스캔 시간: {data.get("scan_time", "N/A")}')
    lines.append(f'에셋 수: {len(assets)}개 | 공용 폴더: {len(common_folders)}개')
    lines.append('')

    if assets:
        lines.append('-' * 100)
        lines.append('📦 신규 에셋 목록')
        lines.append('-' * 100)

        header_format = '{:<50} {:<6} {:<10} {:<30}'
        lines.append(header_format.format('Asset Name', 'Type', 'Maya Files', 'Textures'))
        lines.append('-' * 100)

        # 타입별 그룹화
        by_type = {}
        for asset in assets:
            t = asset.get('asset_type', 'N/A')
            if t not in by_type:
                by_type[t] = []
            by_type[t].append(asset)

        for asset_type in sorted(by_type.keys()):
            type_assets = by_type[asset_type]
            type_label = {"ch": "Character", "bg": "Background", "pr": "Prop", "cam": "Camera"}.get(asset_type, asset_type)
            lines.append(f'\n[{type_label}] - {len(type_assets)}개')

            for asset in type_assets:
                name = asset.get('asset_name', 'N/A')
                maya_count = len(asset.get('maya_files', []))
                tex_count = asset.get('texture_count', 0)

                display_name = name if len(name) <= 48 else name[:45] + '...'
                lines.append(header_format.format(
                    f'  {display_name}',
                    asset_type,
                    str(maya_count),
                    str(tex_count) if tex_count > 0 else '-'
                ))

    if common_folders:
        lines.append('')
        lines.append('-' * 100)
        lines.append('📂 신규 공용 폴더')
        lines.append('-' * 100)

        for cf in common_folders:
            folder_name = cf.get('folder_name', 'N/A')
            nested_count = len(cf.get('nested_assets', []))
            lines.append(f'  📁 {folder_name} (하위 에셋: {nested_count}개)')

    lines.append('')
    return "\n".join(lines)


def generate_full_report(data: dict) -> str:
    """전체 배포 현황 리포트 생성"""
    lines = []

    lines.append('=' * 100)
    lines.append('FTP ASSET DISTRIBUTION REPORT'.center(100))
    lines.append('=' * 100)
    lines.append('')

    # 1. 일반 에셋 배포 현황
    lines.append('📦 일반 에셋 배포 현황')
    lines.append('-' * 100)
    header_format = '{:<50} {:<6} {:<8} {:<30}'
    lines.append(header_format.format('Asset Name', 'Type', '배포횟수', '배포 날짜'))
    lines.append('-' * 100)

    assets = data.get('assets', [])
    for asset_info in sorted(assets, key=lambda x: x['asset_name']):
        asset_name = asset_info['asset_name']
        asset_type = asset_info.get('asset_type', 'N/A')
        dist_count = asset_info['distribution_count']
        dates = ', '.join([d['date'] for d in asset_info['distributions']])

        display_name = asset_name if len(asset_name) <= 48 else asset_name[:45] + '...'
        lines.append(header_format.format(display_name, asset_type, str(dist_count), dates))

    lines.append('')
    lines.append(f'총 일반 에셋: {len(assets)}개')
    lines.append('')

    # 2. 공용 폴더 배포 현황
    lines.append('=' * 100)
    lines.append('📂 공용 폴더 배포 현황')
    lines.append('=' * 100)
    lines.append('')

    common_folders = data.get('common_folders', [])

    for cf in common_folders:
        folder_name = cf['folder_name']
        asset_type = cf['asset_type']
        dist_count = cf['distribution_count']
        dates = [d['date'] for d in cf['distributions']]

        lines.append(f'📁 {folder_name} ({asset_type})')
        lines.append(f'   배포 횟수: {dist_count}회')
        lines.append(f'   배포 날짜: {", ".join(dates)}')

        multi_date_nested = cf.get('multi_date_nested_assets', [])

        if multi_date_nested:
            lines.append(f'   여러 날짜 중첩 에셋: {len(multi_date_nested)}개')
            lines.append('')
            nested_header = '{:<60} {:<10} {:<20}'
            lines.append('   ' + nested_header.format('중첩 에셋 경로', '배포횟수', '날짜'))
            lines.append('   ' + '-' * 90)

            for na in multi_date_nested:
                asset_path = na['asset_path']
                na_dist_count = na['distribution_count']
                na_dates = ', '.join([d['date'] for d in na['distributions']])

                display_path = asset_path if len(asset_path) <= 58 else asset_path[:55] + '...'
                lines.append('   ' + nested_header.format(display_path, str(na_dist_count), na_dates))

            if cf.get('note'):
                lines.append(f'   📝 {cf["note"]}')
        else:
            lines.append('   ℹ️  단일 날짜 배포만 존재')

        lines.append('')

    lines.append('=' * 100)
    lines.append(f'총 공용 폴더: {len(common_folders)}개')
    lines.append('=' * 100)

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="FTP Asset Distribution Report")
    parser.add_argument("--date", type=str, help="특정 날짜 리포트 (예: 251126)")
    parser.add_argument("--save", action="store_true", help="파일로 저장")
    parser.add_argument("--output", type=str, help="출력 파일 경로")

    args = parser.parse_args()

    # 배포 현황 데이터 로드
    data = load_distribution_data()
    if not data:
        return

    # 리포트 생성
    report_lines = []

    # 1. 당일/특정 날짜 신규 데이터 리포트
    if args.date:
        target_dates = [args.date]
    else:
        # 최근 1개 날짜 (가장 최신)
        target_dates = get_latest_dates(1)

    for date in target_dates:
        daily_report = generate_daily_report(date)
        report_lines.append(daily_report)
        report_lines.append('')

    # 2. 전체 배포 현황 리포트
    full_report = generate_full_report(data)
    report_lines.append(full_report)

    # 최종 리포트
    final_report = "\n".join(report_lines)

    # 출력
    print(final_report)

    # 파일 저장
    if args.save:
        if args.output:
            output_path = args.output
        else:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = os.path.join(SCRIPT_DIR, f"ftp_report_{timestamp}.txt")

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(final_report)

        print(f"\n✓ 리포트 저장: {output_path}")


if __name__ == "__main__":
    main()
