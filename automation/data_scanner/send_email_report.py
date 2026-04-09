#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FTP Asset Report 이메일 발송 스크립트

사용법:
    python3 send_email_report.py                    # 리포트 이메일 발송
    python3 send_email_report.py --dry-run          # 이메일 내용만 출력 (발송 안함)
    python3 send_email_report.py --date 251126      # 특정 날짜 리포트 발송
"""

import os
import sys
import json
import smtplib
import ssl
import argparse
import urllib.request
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header

# 경로 설정
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
CONFIG_PATH = os.path.join(PROJECT_ROOT, "config", "config.json")
FTP_ROOT = "/show/TPM2/management/data/ftp/X/p46_tpmovie"


def load_config() -> dict:
    """설정 파일 로드"""
    if not os.path.exists(CONFIG_PATH):
        print(f"⚠ 설정 파일이 없습니다: {CONFIG_PATH}")
        return {}

    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_distribution_data() -> dict:
    """배포 현황 JSON 로드"""
    json_path = os.path.join(FTP_ROOT, ".asset_distribution.json")
    if not os.path.exists(json_path):
        return None

    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_date_index(date: str) -> dict:
    """특정 날짜의 .asset_index.json 로드"""
    json_path = os.path.join(FTP_ROOT, date, ".asset_index.json")
    if not os.path.exists(json_path):
        return None

    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_invalid_structure(date: str = None) -> list:
    """비정상 폴더 구조 JSON 로드

    Args:
        date: 특정 날짜만 필터링 (None이면 전체)

    Returns:
        비정상 구조 항목 리스트
    """
    json_path = os.path.join(FTP_ROOT, ".invalid_structure.json")
    if not os.path.exists(json_path):
        return []

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    items = data.get("invalid_items", [])

    if date:
        # 특정 날짜만 필터링
        items = [item for item in items if item.get("date") == date]

    return items


def get_latest_date() -> str:
    """최신 날짜 폴더 가져오기"""
    import re
    dates = []
    for item in os.listdir(FTP_ROOT):
        item_path = os.path.join(FTP_ROOT, item)
        if os.path.isdir(item_path) and re.match(r'^\d{6}(_\d+)?$', item):
            dates.append(item)
    return sorted(dates, reverse=True)[0] if dates else None


def generate_html_report(date: str, distribution_data: dict, summary_only: bool = False, asset_filter: list = None) -> str:
    """HTML 형식 리포트 생성 (Style 2: PM실 입고 공지 형식)

    Args:
        summary_only: True면 전체 배포 현황 리스트 생략, 요약만 표시
        asset_filter: 포함할 에셋 이름 목록 (None이면 전체 포함)

    Style 2 Format:
        안녕하세요 / PM실 심채원입니다.
        전달 데이터 / cha / 에셋명 (한글명)
        이상입니다. 감사합니다.
    """
    date_data = load_date_index(date)
    
    # 해당 날짜의 공용 폴더 정보 가져오기 (.asset_index.json이 없는 경우)
    date_common_folders = []
    if distribution_data and distribution_data.get('common_folders'):
        for folder in distribution_data['common_folders']:
            for distribution in folder.get('distributions', []):
                if distribution.get('date') == date:
                    date_common_folders.append({
                        'folder_name': folder['folder_name'],
                        'file_size': distribution.get('file_size', 0),
                        'nested_assets': []  # 간단하게 처리
                    })
                    break

    # date_data가 없으면 공용 폴더만으로 생성
    if not date_data and date_common_folders:
        date_data = {
            'assets': [],
            'common_folders': date_common_folders
        }

    # 에셋 필터링 적용
    if date_data and asset_filter is not None:
        filtered_assets = [
            a for a in date_data.get('assets', [])
            if a.get('asset_name', '') in asset_filter
        ]
        date_data = dict(date_data)  # 복사본 생성
        date_data['assets'] = filtered_assets

    # 간단한 HTML (스팸 필터 회피)
    html = """<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="font-family:sans-serif;line-height:1.8;">
<p>안녕하세요</p>
<p>아래 내용 확인 부탁드립니다.</p>
"""

    # 전달 데이터 섹션
    if date_data:
        assets = date_data.get('assets', [])
        common_folders = date_data.get('common_folders', [])

        html += "<p><b>• 전달 데이터</b></p>\n"

        if assets:
            # 타입별 그룹화
            by_type = {}
            for asset in assets:
                t = asset.get('asset_type', 'N/A')
                if t not in by_type:
                    by_type[t] = []
                by_type[t].append(asset)

            # 타입 순서: ch → pr → bg → cam
            type_order = ['ch', 'pr', 'bg', 'cam']
            type_labels = {
                'ch': 'cha',
                'pr': 'prop',
                'bg': 'env (BG)',
                'cam': 'cam'
            }

            for asset_type in type_order:
                if asset_type not in by_type:
                    continue

                type_label = type_labels.get(asset_type, asset_type)
                html += f"<p>&nbsp;&nbsp;○ {type_label}</p>\n"
                for asset in by_type[asset_type]:
                    name = asset.get('asset_name', 'N/A')
                    html += f"<p>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;• {name}</p>\n"

        # 공용 폴더 목록 표시
        if common_folders:
            html += "<p>&nbsp;&nbsp;○ 공용 폴더</p>\n"
            for folder in common_folders:
                folder_name = folder.get('folder_name', 'N/A')
                nested_assets = folder.get('nested_assets', [])
                nested_count = len(nested_assets) if nested_assets else 0
                if nested_count > 0:
                    html += f"<p>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;• {folder_name} ({nested_count}개 하위 에셋)</p>\n"
                else:
                    html += f"<p>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;• {folder_name}</p>\n"

    # 전달 경로 섹션
    html += """<p><b>• 전달 경로</b></p>
<p>&nbsp;&nbsp;○ 작업 경로</p>
<p>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;• /show/TPM2/X_proxy/p46_tpmovie/master/각 어셋</p>
"""

    # 비정상 폴더 구조 경고 섹션
    invalid_items = load_invalid_structure(date)
    if invalid_items:
        html += "<p><b>⚠️ 규칙에 맞지 않는 폴더 구조</b></p>\n"
        html += "<p>아래 폴더는 복사되지 않았습니다. 담당자 확인이 필요합니다.</p>\n"
        for item in invalid_items:
            folder_name = item.get('folder_name', 'N/A')
            contents = ", ".join(item.get('contents', [])[:3])
            if len(item.get('contents', [])) > 3:
                contents += f" 외 {len(item.get('contents', [])) - 3}개"
            html += f"<p>&nbsp;&nbsp;• {folder_name}: {contents}</p>\n"

    # 마무리 인사
    html += """<p>이상입니다.<br>감사합니다.</p>
</body>
</html>
"""

    return html


def generate_text_report(date: str, distribution_data: dict, asset_filter: list = None) -> str:
    """텍스트 형식 리포트 생성 (Style 2: PM실 입고 공지 형식)

    Args:
        asset_filter: 포함할 에셋 이름 목록 (None이면 전체 포함)

    Style 2 Format:
        안녕하세요 / PM실 심채원입니다.
        전달 데이터 / cha / 에셋명 (한글명)
        이상입니다. 감사합니다.
    """
    date_data = load_date_index(date)
    
    # 해당 날짜의 공용 폴더 정보 가져오기 (.asset_index.json이 없는 경우)
    date_common_folders = []
    if distribution_data and distribution_data.get('common_folders'):
        for folder in distribution_data['common_folders']:
            for distribution in folder.get('distributions', []):
                if distribution.get('date') == date:
                    date_common_folders.append({
                        'folder_name': folder['folder_name'],
                        'file_size': distribution.get('file_size', 0),
                        'nested_assets': []  # 간단하게 처리
                    })
                    break

    # date_data가 없으면 공용 폴더만으로 생성
    if not date_data and date_common_folders:
        date_data = {
            'assets': [],
            'common_folders': date_common_folders
        }

    # 에셋 필터링 적용
    if date_data and asset_filter is not None:
        filtered_assets = [
            a for a in date_data.get('assets', [])
            if a.get('asset_name', '') in asset_filter
        ]
        date_data = dict(date_data)  # 복사본 생성
        date_data['assets'] = filtered_assets

    lines = []

    # 인사말
    lines.append("안녕하세요")
    lines.append("")
    lines.append("아래 내용 확인 부탁드립니다.")
    lines.append("")

    # 전달 데이터 섹션
    if date_data:
        assets = date_data.get('assets', [])
        common_folders = date_data.get('common_folders', [])

        lines.append("• 전달 데이터")

        if assets:
            # 타입별 그룹화
            by_type = {}
            for asset in assets:
                t = asset.get('asset_type', 'N/A')
                if t not in by_type:
                    by_type[t] = []
                by_type[t].append(asset)

            # 타입 순서: ch → pr → bg → cam
            type_order = ['ch', 'pr', 'bg', 'cam']
            type_labels = {
                'ch': 'cha',
                'pr': 'prop',
                'bg': 'env (BG)',
                'cam': 'cam'
            }

            for asset_type in type_order:
                if asset_type not in by_type:
                    continue

                type_label = type_labels.get(asset_type, asset_type)
                lines.append(f"  ○ {type_label}")
                for asset in by_type[asset_type]:
                    name = asset.get('asset_name', 'N/A')
                    lines.append(f"     • {name}")

        # 공용 폴더 목록 표시
        if common_folders:
            lines.append("  ○ 공용 폴더")
            for folder in common_folders:
                folder_name = folder.get('folder_name', 'N/A')
                nested_assets = folder.get('nested_assets', [])
                nested_count = len(nested_assets) if nested_assets else 0
                if nested_count > 0:
                    lines.append(f"     {folder_name} ({nested_count}개 하위 에셋)")
                else:
                    lines.append(f"     {folder_name}")

    # 전달 경로 섹션
    lines.append("")
    lines.append("• 전달 경로")
    lines.append("  ○ 작업 경로")
    lines.append("     • /show/TPM2/X_proxy/p46_tpmovie/master/각 어셋")

    # 비정상 폴더 구조 경고 섹션
    invalid_items = load_invalid_structure(date)
    if invalid_items:
        lines.append("")
        lines.append("⚠️ 규칙에 맞지 않는 폴더 구조")
        lines.append("아래 폴더는 복사되지 않았습니다. 담당자 확인이 필요합니다.")
        for item in invalid_items:
            folder_name = item.get('folder_name', 'N/A')
            contents = ", ".join(item.get('contents', [])[:3])
            if len(item.get('contents', [])) > 3:
                contents += f" 외 {len(item.get('contents', [])) - 3}개"
            lines.append(f"  {folder_name}: {contents}")

    # 마무리 인사
    lines.append("")
    lines.append("이상입니다.")
    lines.append("감사합니다.")

    return "\n".join(lines)


def send_email(recipients: list, subject: str, html_content: str,
               text_content: str, sender: str, smtp_server: str,
               dry_run: bool = False, text_only: bool = False) -> bool:
    """이메일 발송

    Args:
        text_only: True면 텍스트만 발송 (HTML 스팸 필터 회피)
    """

    if text_only:
        # 텍스트 전용 (스팸 필터 회피)
        msg = MIMEText(text_content, 'plain', _charset='utf-8')
        msg['Subject'] = Header(subject, 'utf-8')
        msg['From'] = sender
        msg['To'] = ", ".join(recipients)
    else:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = Header(subject, 'utf-8')
        msg['From'] = sender
        msg['To'] = ", ".join(recipients)

        # 텍스트 버전 (이메일 클라이언트가 HTML을 지원하지 않을 경우)
        part1 = MIMEText(text_content, 'plain', _charset='utf-8')
        msg.attach(part1)

        # HTML 버전
        part2 = MIMEText(html_content, 'html', _charset='utf-8')
        msg.attach(part2)

    if dry_run:
        print("=" * 60)
        print("📧 이메일 미리보기 (Dry Run)")
        print("=" * 60)
        print(f"From: {sender}")
        print(f"To: {', '.join(recipients)}")
        print(f"Subject: {subject}")
        print("-" * 60)
        print(text_content[:2000])
        if len(text_content) > 2000:
            print("... (truncated)")
        print("=" * 60)
        return True

    try:
        s = smtplib.SMTP(smtp_server)
        s.starttls()
        s.sendmail(sender, recipients, msg.as_string())
        print(" >>> Send mail !!!")
        s.quit()
        return True
    except Exception as e:
        print(f"⚠ 이메일 발송 실패: {e}")
        return False


def generate_google_chat_card(date: str, date_data: dict, distribution_data: dict, summary_only: bool = False) -> dict:
    """Google Chat Cards V2 형식 메시지 생성 (이메일과 유사한 레이아웃)

    Args:
        summary_only: True면 전체 배포 현황 리스트 생략, 요약만 표시
    """
    sections = []

    # 헤더 정보 섹션
    header_widgets = [{
        "decoratedText": {
            "topLabel": "스캔 날짜",
            "text": date,
            "startIcon": {"knownIcon": "CALENDAR"}
        }
    }, {
        "decoratedText": {
            "topLabel": "발송 시간",
            "text": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "startIcon": {"knownIcon": "CLOCK"}
        }
    }]
    sections.append({"header": "📦 FTP Asset Report", "widgets": header_widgets})

    # 신규 데이터 섹션
    if date_data:
        assets = date_data.get('assets', [])
        common_folders = date_data.get('common_folders', [])

        new_data_widgets = [{
            "decoratedText": {
                "topLabel": "신규 데이터 요약",
                "text": f"에셋: {len(assets)}개 | 공용 폴더: {len(common_folders)}개",
                "startIcon": {"knownIcon": "STAR"}
            }
        }]

        if assets:
            # 타입별 그룹화
            by_type = {}
            for asset in assets:
                t = asset.get('asset_type', 'N/A')
                if t not in by_type:
                    by_type[t] = []
                by_type[t].append(asset)

            # 각 타입별 에셋 목록 (전체 표시)
            asset_text_lines = []
            for asset_type in sorted(by_type.keys()):
                type_label = {"ch": "Character", "bg": "Background", "pr": "Prop", "cam": "Camera"}.get(asset_type, asset_type)
                type_assets = by_type[asset_type]
                asset_text_lines.append(f"<b>[{type_label}] - {len(type_assets)}개</b>")
                for asset in type_assets:  # 전체 표시
                    name = asset.get('asset_name', 'N/A')
                    maya_count = len(asset.get('maya_files', []))
                    image_count = asset.get('texture_count', 0)
                    info_parts = []
                    if maya_count > 0:
                        info_parts.append(f"Maya: {maya_count}")
                    if image_count > 0:
                        info_parts.append(f"Img: {image_count}")
                    info_str = f" ({', '.join(info_parts)})" if info_parts else ""
                    asset_text_lines.append(f"  • {name}{info_str}")

            new_data_widgets.append({
                "textParagraph": {"text": "\n".join(asset_text_lines)}
            })

        # 공용 폴더 목록 표시
        if common_folders:
            folder_lines = ["<b>📁 공용 폴더</b>"]
            for folder in common_folders:
                folder_name = folder.get('folder_name', 'N/A')
                file_size = folder.get('file_size', 0)
                nested_assets = folder.get('nested_assets', [])
                # 크기를 GB/MB로 변환
                if file_size >= 1024 * 1024 * 1024:
                    size_str = f"{file_size / (1024 * 1024 * 1024):.1f} GB"
                elif file_size >= 1024 * 1024:
                    size_str = f"{file_size / (1024 * 1024):.1f} MB"
                else:
                    size_str = f"{file_size / 1024:.1f} KB"
                folder_lines.append(f"  • <b>{folder_name}</b> ⭐ ({size_str})")
                # 하위 에셋 목록 추가
                for nested in nested_assets:
                    nested_name = nested.get('name', 'N/A')
                    nested_size = nested.get('file_size', 0)
                    if nested_size >= 1024 * 1024 * 1024:
                        nested_size_str = f"{nested_size / (1024 * 1024 * 1024):.1f}GB"
                    elif nested_size >= 1024 * 1024:
                        nested_size_str = f"{nested_size / (1024 * 1024):.0f}MB"
                    else:
                        nested_size_str = f"{nested_size / 1024:.0f}KB"
                    folder_lines.append(f"      └ {nested_name} ({nested_size_str})")
            new_data_widgets.append({
                "textParagraph": {"text": "\n".join(folder_lines)}
            })

        sections.append({"header": f"📅 [{date}] 신규 에셋", "widgets": new_data_widgets})

    # 비정상 폴더 구조 경고 섹션 (신규 에셋 바로 뒤)
    invalid_items = load_invalid_structure(date)
    if invalid_items:
        warning_lines = ["<b>⚠️ 아래 폴더는 복사되지 않았습니다</b>"]
        warning_lines.append("담당자 확인이 필요합니다.\n")

        for item in invalid_items:
            folder_name = item.get('folder_name', 'N/A')
            contents = ", ".join(item.get('contents', [])[:3])
            if len(item.get('contents', [])) > 3:
                contents += f" 외 {len(item.get('contents', [])) - 3}개"
            warning_lines.append(f"  • <b>{folder_name}</b>: {contents}")

        warning_widgets = [{"textParagraph": {"text": "\n".join(warning_lines)}}]
        sections.append({"header": "⚠️ 규칙 외 폴더", "widgets": warning_widgets})

    # 전체 배포 현황 섹션
    if distribution_data:
        total_assets = len(distribution_data.get('assets', []))
        multi_date_count = distribution_data.get('multi_date_asset_count', 0)
        common_folder_count = len(distribution_data.get('common_folders', []))

        dist_widgets = [{
            "columns": {
                "columnItems": [
                    {"horizontalSizeStyle": "FILL_AVAILABLE_SPACE", "horizontalAlignment": "CENTER",
                     "verticalAlignment": "CENTER", "widgets": [
                         {"decoratedText": {"topLabel": "총 에셋", "text": f"<b>{total_assets}</b>개"}}
                     ]},
                    {"horizontalSizeStyle": "FILL_AVAILABLE_SPACE", "horizontalAlignment": "CENTER",
                     "verticalAlignment": "CENTER", "widgets": [
                         {"decoratedText": {"topLabel": "2회+ 배포", "text": f"<b>{multi_date_count}</b>개"}}
                     ]},
                    {"horizontalSizeStyle": "FILL_AVAILABLE_SPACE", "horizontalAlignment": "CENTER",
                     "verticalAlignment": "CENTER", "widgets": [
                         {"decoratedText": {"topLabel": "공용 폴더", "text": f"<b>{common_folder_count}</b>개"}}
                     ]}
                ]
            }
        }]

        # 전체 에셋 배포 현황 (summary_only가 False일 때만)
        if not summary_only:
            all_assets = distribution_data.get('assets', [])
            if all_assets:
                asset_lines = ["<b>📋 전체 에셋 배포 현황</b>"]
                for asset in sorted(all_assets, key=lambda x: x.get('asset_name', '')):
                    name = asset.get('asset_name', 'N/A')
                    asset_type = asset.get('asset_type', 'N/A')
                    dist_count = asset.get('distribution_count', 0)
                    dates = ', '.join([d['date'] for d in asset.get('distributions', [])])
                    asset_lines.append(f"  • {name} ({asset_type}) - {dist_count}회 - {dates}")

                dist_widgets.append({"textParagraph": {"text": "\n".join(asset_lines)}})

        sections.append({"header": "📊 전체 배포 현황", "widgets": dist_widgets})

    # Cards V2 형식
    return {
        "cardsV2": [{
            "cardId": f"ftp-report-{date}",
            "card": {
                "header": {
                    "title": "FTP Asset Distribution Report",
                    "subtitle": f"날짜: {date}",
                    "imageUrl": "https://www.gstatic.com/images/branding/product/2x/drive_2020q4_48dp.png",
                    "imageType": "CIRCLE"
                },
                "sections": sections
            }
        }]
    }


def send_google_chat(webhook_url: str, payload: dict, dry_run: bool = False) -> bool:
    """Google Chat 웹훅으로 메시지 발송 (Cards V2 지원)"""
    if dry_run:
        print("\n" + "=" * 60)
        print("💬 Google Chat 미리보기 (Dry Run)")
        print("=" * 60)
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        print("=" * 60)
        return True

    # SSL 인증서 검증 비활성화
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    payload_bytes = json.dumps(payload).encode('utf-8')

    request = urllib.request.Request(
        webhook_url,
        data=payload_bytes,
        headers={"Content-Type": "application/json; charset=UTF-8"}
    )

    try:
        with urllib.request.urlopen(request, timeout=10, context=ssl_context) as response:
            if response.status == 200:
                print(" >>> Send Google Chat !!!")
                return True
            else:
                print(f"⚠ Google Chat 응답 코드: {response.status}")
                return False
    except Exception as e:
        print(f"⚠ Google Chat 발송 실패: {e}")
        return False


def load_copied_assets_filter(assets_file: str) -> list:
    """복사된 에셋 목록 파일 로드 (필터링용)

    Args:
        assets_file: .copied_assets_{date}.json 파일 경로

    Returns:
        복사된 에셋 이름 목록 (없으면 None - 전체 포함)
    """
    if not assets_file or not os.path.exists(assets_file):
        return None

    try:
        with open(assets_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get('copied_assets', None)
    except:
        return None


def main():
    parser = argparse.ArgumentParser(description="FTP Asset Report 이메일 발송")
    parser.add_argument("--date", type=str, help="특정 날짜 리포트 (예: 251126)")
    parser.add_argument("--dry-run", action="store_true", help="이메일 미리보기 (발송 안함)")
    parser.add_argument("--text-only", action="store_true", help="텍스트 형식만 발송")
    parser.add_argument("--full", action="store_true", help="전체 에셋 배포 현황 리스트 포함 (기본: 요약만)")
    parser.add_argument("--assets-file", type=str, help="복사된 에셋 목록 파일 (이 파일의 에셋만 이메일에 포함)")

    args = parser.parse_args()

    # summary_only: 기본은 True (요약만), --full 옵션 시 False (전체 리스트)
    summary_only = not args.full

    # 설정 로드
    config = load_config()
    if not config:
        print("⚠ 설정 파일을 로드할 수 없습니다.")
        return

    email_config = config.get('email', {})
    recipients = email_config.get('recipients', [])
    sender = email_config.get('sender', 'ftp-scanner@m83.co.kr')
    smtp_server = email_config.get('smtp_server', 'mail.m83.com')
    subject_prefix = email_config.get('subject_prefix', '[FTP Report]')

    if not recipients:
        print("⚠ 수신자 이메일이 설정되지 않았습니다.")
        return

    # 날짜 결정
    target_date = args.date if args.date else get_latest_date()
    if not target_date:
        print("⚠ 처리할 날짜 폴더가 없습니다.")
        return

    # 복사된 에셋 필터 로드
    asset_filter = load_copied_assets_filter(args.assets_file) if args.assets_file else None

    print(f"📧 FTP Asset Report 이메일 발송")
    print(f"   날짜: {target_date}")
    print(f"   수신자: {', '.join(recipients)}")
    if asset_filter:
        print(f"   필터: {len(asset_filter)}개 에셋만 포함")

    # 배포 현황 데이터 로드
    distribution_data = load_distribution_data()

    # 에셋 데이터 확인 (필터 적용 후)
    date_data = load_date_index(target_date)
    if date_data and asset_filter is not None:
        filtered_assets = [
            a for a in date_data.get('assets', [])
            if a.get('asset_name', '') in asset_filter
        ]
        # 공용 폴더는 항상 포함
        common_folders = date_data.get('common_folders', [])
        
        if not filtered_assets and not common_folders:
            print(f"⚠ 이메일에 포함할 에셋이 없습니다.")
            print(f"   필터: {asset_filter}")
            print(f"   .asset_index.json 에셋: {[a.get('asset_name') for a in date_data.get('assets', [])]}")
            print(f"   .asset_index.json 공용 폴더: {[f.get('folder_name') for f in common_folders]}")
            if common_folders:
                print("   → 공용 폴더가 있으므로 이메일을 발송합니다.")
            else:
                print("   → .asset_index.json에 해당 에셋이 없어서 이메일 발송을 건너뜁니다.")
                return
    elif date_data:
        if not date_data.get('assets', []) and not date_data.get('common_folders', []):
            print("⚠ 이메일에 포함할 에셋이 없습니다. 발송을 건너뜁니다.")
            return

    # 리포트 생성 (필터 적용)
    text_report = generate_text_report(target_date, distribution_data, asset_filter=asset_filter)
    html_report = generate_html_report(target_date, distribution_data, summary_only=summary_only, asset_filter=asset_filter)

    # 제목 생성 (Style 2: [하츄핑2] MMDD / 어셋 데이터 입고 공지)
    display_date = target_date[2:] if len(target_date) == 6 else target_date  # 251128 → 1128
    subject = f"[하츄핑2] {display_date} / 어셋 데이터 입고 공지"

    # 이메일 발송
    email_success = send_email(
        recipients=recipients,
        subject=subject,
        html_content=html_report,
        text_content=text_report,
        sender=sender,
        smtp_server=smtp_server,
        dry_run=args.dry_run,
        text_only=args.text_only
    )

    if email_success:
        print(f"✓ 이메일 {'미리보기' if args.dry_run else '발송'} 완료")
    else:
        print("✗ 이메일 발송 실패")

    # Google Chat 발송 (Cards V2 형식)
    google_chat_config = config.get('google_chat', {})
    if google_chat_config.get('enabled', False):
        webhook_url = google_chat_config.get('webhook_url', '')
        if webhook_url:
            date_data = load_date_index(target_date)
            chat_payload = generate_google_chat_card(target_date, date_data, distribution_data, summary_only=summary_only)
            chat_success = send_google_chat(webhook_url, chat_payload, dry_run=args.dry_run)

            if chat_success:
                print(f"✓ Google Chat {'미리보기' if args.dry_run else '발송'} 완료")
            else:
                print("✗ Google Chat 발송 실패")
        else:
            print("⚠ Google Chat webhook URL이 설정되지 않았습니다.")


if __name__ == "__main__":
    main()
