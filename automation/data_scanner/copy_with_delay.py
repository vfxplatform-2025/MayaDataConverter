#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
백그라운드 복사 스크립트 (10분 대기 후 복사)
크론에서 호출되어 백그라운드로 실행됨

사용법:
    # 백그라운드 실행 (크론에서 호출)
    nohup python3 copy_with_delay.py --date 251126 &

    # 테스트 (대기 시간 짧게)
    python3 copy_with_delay.py --date 251126 --delay 10 --dry-run

    # 테스트 폴더로 복사 (실제 복사)
    python3 copy_with_delay.py --date 251126 --dest /show/TPM2/D/p46_tpmovie/master

옵션:
    --date      복사할 날짜 폴더 (필수)
    --delay     대기 시간 초 (기본: 600초=10분)
    --dry-run   명령어만 출력 (실제 복사 안함)
    --dest      복사 대상 경로 (테스트용, 기본: X_proxy)
    --no-notify 완료 알림 안함
"""

import os
import sys
import json
import time
import subprocess
import argparse
from datetime import datetime
from typing import List, Dict, Optional

# ShotGrid API 로드
try:
    import shotgun_api3
    SHOTGUN_AVAILABLE = True
except ImportError:
    SHOTGUN_AVAILABLE = False


# 경로 설정
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
CONFIG_PATH = os.path.join(PROJECT_ROOT, "config", "config.json")
LOG_DIR = "/core/log/crondtool"

# 모든 설정은 config/config.json에서 로드
# - shotgun: site, script_name, api_key, proxy, project_id
# - ftp_copy: delay_seconds, ftp_root, xproxy_root
# - websocket: enabled, server_url
# - email: recipients, sender, smtp_server, subject_prefix
# - google_chat: enabled, webhook_url

# 허용된 폴더
ASSET_TYPES = ['ch', 'bg', 'cam', 'pr']
COMMON_FOLDERS = ['Models', 'forest_proxy', 'town_proxy', 'Landscape', 'sea_plant']

# FTP 루트 경로
FTP_ROOT = "/show/TPM2/management/data/ftp/X/p46_tpmovie"

# 처리된 에셋 기록 파일 (FTP 루트에 저장)
PROCESSED_ASSETS_FILE = "/show/TPM2/management/data/ftp/X/p46_tpmovie/.processed_assets.json"

# 처리된 날짜 기록 파일 (메인 기준)
PROCESSED_DATES_FILE = "/show/TPM2/management/data/ftp/X/p46_tpmovie/.processed_dates"

# 락 파일 경로 템플릿
LOCK_FILE_TEMPLATE = "/show/TPM2/management/data/ftp/X/p46_tpmovie/.copy_lock_{date}"

# 로그 파일 핸들 (전역)
_log_file = None
_current_date = None  # 현재 처리 중인 날짜 (락 파일 정리용)


def load_processed_assets() -> Dict:
    """처리된 에셋 목록 로드"""
    if os.path.exists(PROCESSED_ASSETS_FILE):
        try:
            with open(PROCESSED_ASSETS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {"processed_assets": {}}


def save_processed_assets(data: Dict):
    """처리된 에셋 목록 저장"""
    try:
        with open(PROCESSED_ASSETS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        log(f"⚠ 처리 기록 저장 실패: {e}")


def mark_asset_as_processed(asset_key: str):
    """에셋을 처리 완료로 기록"""
    data = load_processed_assets()
    data["processed_assets"][asset_key] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_processed_assets(data)


def get_asset_key(date: str, asset_type: str, asset_name: str) -> str:
    """에셋 고유 키 생성 (날짜/타입/이름)"""
    return f"{date}/{asset_type}/{asset_name}"


def mark_date_as_processed(date: str):
    """날짜를 처리 완료로 기록 (.processed_dates에 추가)"""
    try:
        # 기존 날짜 목록 로드
        existing_dates = set()
        if os.path.exists(PROCESSED_DATES_FILE):
            with open(PROCESSED_DATES_FILE, 'r', encoding='utf-8') as f:
                existing_dates = set(line.strip() for line in f if line.strip())

        # 이미 있으면 스킵
        if date in existing_dates:
            return

        # 날짜 추가
        existing_dates.add(date)

        # 정렬하여 저장
        sorted_dates = sorted(existing_dates)
        with open(PROCESSED_DATES_FILE, 'w', encoding='utf-8') as f:
            f.write('\n'.join(sorted_dates) + '\n')

        log(f"✓ 처리 완료 날짜 기록: {date}")
    except Exception as e:
        log(f"⚠ 날짜 기록 실패: {e}")


def init_log_file(date: str):
    """로그 파일 초기화"""
    global _log_file
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        log_filename = f"ftp_copy_{date}.log"
        log_path = os.path.join(LOG_DIR, log_filename)
        _log_file = open(log_path, 'a', encoding='utf-8')
        _log_file.write(f"\n{'='*70}\n")
        _log_file.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] === 복사 작업 시작 ===\n")
        _log_file.flush()
    except Exception as e:
        print(f"⚠ 로그 파일 생성 실패: {e}")
        _log_file = None


def close_log_file():
    """로그 파일 닫기"""
    global _log_file
    if _log_file:
        try:
            _log_file.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] === 복사 작업 종료 ===\n")
            _log_file.write(f"{'='*70}\n")
            _log_file.close()
        except:
            pass
        _log_file = None


def cleanup_lock_file():
    """락 파일 정리 (스크립트 종료 시 호출)"""
    global _current_date
    if _current_date:
        lock_file = LOCK_FILE_TEMPLATE.format(date=_current_date)
        try:
            if os.path.exists(lock_file):
                os.remove(lock_file)
                log(f"✓ 락 파일 정리: {lock_file}")
        except Exception as e:
            log(f"⚠ 락 파일 정리 실패: {e}")


def log(message: str):
    """로그 출력 (콘솔 + 파일)"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_line = f"[{timestamp}] {message}"
    print(log_line)

    # 파일에도 기록
    if _log_file:
        try:
            _log_file.write(log_line + "\n")
            _log_file.flush()
        except:
            pass


def load_config() -> Dict:
    """설정 파일 로드"""
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {}


def send_unregistered_asset_email(unregistered_assets: List[Dict], ftp_date: str) -> bool:
    """
    ShotGrid 미등록 에셋 알림 이메일 발송

    Args:
        unregistered_assets: 미등록 에셋 목록
        ftp_date: FTP 날짜

    Returns:
        발송 성공 여부
    """
    config = load_config()
    email_config = config.get('email', {})

    recipients = email_config.get('recipients', [])
    sender = email_config.get('sender', 'ftp-scanner@m83.co.kr')
    smtp_server = email_config.get('smtp_server', 'mail.m83.com')

    if not recipients:
        log("⚠ 이메일 수신자가 설정되지 않았습니다")
        return False

    # 타입별 그룹화
    by_type = {}
    for asset in unregistered_assets:
        t = asset.get('type', 'N/A')
        if t not in by_type:
            by_type[t] = []
        by_type[t].append(asset)

    type_labels = {'ch': 'cha', 'pr': 'prop', 'bg': 'env (BG)', 'cam': 'cam'}

    # 이메일 본문 생성
    lines = []
    lines.append("안녕하세요")
    lines.append("")
    lines.append("아래 에셋은 ShotGrid의 scene_description에 등록되어 있지 않아 복사되지 않았습니다.")
    lines.append("담당자 확인 후 ShotGrid에 등록해 주세요.")
    lines.append("")
    lines.append("• 복사되지 않은 에셋")

    for asset_type in ['ch', 'pr', 'bg', 'cam']:
        if asset_type not in by_type:
            continue
        type_label = type_labels.get(asset_type, asset_type)
        lines.append(f"  ○ {type_label}")
        for asset in by_type[asset_type]:
            name = asset.get('name', 'N/A')
            lines.append(f"     • {name}")

    lines.append("")
    lines.append("• FTP 경로")
    lines.append(f"  ○ /show/TPM2/management/data/ftp/X/p46_tpmovie/{ftp_date}/")
    lines.append("")
    lines.append("이상입니다.")
    lines.append("감사합니다.")

    text_content = "\n".join(lines)

    # 제목 생성
    display_date = ftp_date[2:] if len(ftp_date) == 6 else ftp_date
    subject = f"[하츄핑2] {display_date} / ⚠️ ShotGrid 미등록 에셋 알림"

    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.header import Header

        msg = MIMEText(text_content, 'plain', _charset='utf-8')
        msg['Subject'] = Header(subject, 'utf-8')
        msg['From'] = sender
        msg['To'] = ", ".join(recipients)

        s = smtplib.SMTP(smtp_server)
        s.starttls()
        s.sendmail(sender, recipients, msg.as_string())
        s.quit()

        log("✓ 미등록 에셋 알림 이메일 발송 완료")
        return True

    except Exception as e:
        log(f"⚠ 미등록 에셋 알림 이메일 발송 실패: {e}")
        return False


def send_notification(message: str, webhook_url: str = None) -> bool:
    """알림 전송 (Google Chat with proxy)"""
    config = load_config()
    google_chat_config = config.get('google_chat', {})
    network_config = config.get('network', {})

    if not webhook_url:
        if not google_chat_config.get('enabled', False):
            log("⚠ Google Chat이 비활성화됨")
            return False
        webhook_url = google_chat_config.get('webhook_url', '')

    if not webhook_url:
        log("⚠ Webhook URL이 설정되지 않음")
        return False

    try:
        import urllib.request

        # 프록시 설정 (network.proxy 사용)
        proxy = network_config.get('proxy', '')
        if proxy:
            proxy_url = f"http://{proxy}" if not proxy.startswith('http') else proxy
            proxy_handler = urllib.request.ProxyHandler({
                'http': proxy_url,
                'https': proxy_url
            })
            opener = urllib.request.build_opener(proxy_handler)
        else:
            opener = urllib.request.build_opener()

        payload = json.dumps({"text": message}).encode('utf-8')
        request = urllib.request.Request(
            webhook_url,
            data=payload,
            headers={"Content-Type": "application/json; charset=UTF-8"}
        )

        with opener.open(request, timeout=30) as response:
            if response.status == 200:
                log("✓ Google Chat 알림 전송 완료")
                return True

    except Exception as e:
        log(f"⚠ 알림 전송 실패: {e}")

    return False


def get_shotgun_connection():
    """ShotGrid 연결 (config에서 설정 로드)"""
    if not SHOTGUN_AVAILABLE:
        log("⚠ shotgun_api3 모듈이 없습니다")
        return None

    config = load_config()
    sg_config = config.get('shotgun', {})
    network_config = config.get('network', {})

    site = sg_config.get('site', '')
    script_name = sg_config.get('script_name', '')
    api_key = sg_config.get('api_key', '')
    proxy = network_config.get('proxy', '')  # network.proxy 사용

    if not all([site, script_name, api_key]):
        log("⚠ ShotGrid 설정이 config.json에 없습니다")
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
        log(f"⚠ ShotGrid 연결 실패: {e}")
        return None


def check_assets_in_shotgrid(assets: List[Dict]) -> tuple:
    """
    에셋들이 ShotGrid에 등록되어 있는지 확인

    Args:
        assets: 에셋 목록

    Returns:
        (등록된 에셋 목록, 미등록 에셋 목록)
    """
    sg = get_shotgun_connection()
    if not sg:
        log("⚠ ShotGrid 연결 실패 - 모든 에셋을 복사합니다")
        return assets, []

    # config에서 project_id 로드
    config = load_config()
    project_id = config.get('shotgun', {}).get('project_id', 0)
    if not project_id:
        log("⚠ ShotGrid project_id가 없습니다 - 모든 에셋을 복사합니다")
        return assets, []

    project = {"type": "Project", "id": project_id}

    registered_assets = []
    unregistered_assets = []

    for asset in assets:
        asset_name = asset.get('name', '')

        # 공용 폴더는 항상 복사 대상
        if asset.get('is_common', False):
            registered_assets.append(asset)
            continue

        try:
            # scene_description으로 Asset 찾기
            sg_asset = sg.find_one(
                "Asset",
                [
                    ["project", "is", project],
                    ["sg_asset_scene_description", "is", asset_name]
                ],
                ["id", "code"]
            )

            if sg_asset:
                registered_assets.append(asset)
            else:
                unregistered_assets.append(asset)

        except Exception as e:
            log(f"  ⚠ ShotGrid 조회 오류 ({asset_name}): {e}")
            # 오류 시 복사는 진행
            registered_assets.append(asset)

    return registered_assets, unregistered_assets


def update_shotgun_ftp_status(assets: List[Dict], ftp_date: str) -> int:
    """
    복사된 에셋들의 ShotGrid 필드 업데이트

    Args:
        assets: 복사된 에셋 목록
        ftp_date: FTP 날짜 (예: 251127)

    Returns:
        업데이트된 에셋 수
    """
    sg = get_shotgun_connection()
    if not sg:
        return 0

    # config에서 project_id 로드
    config = load_config()
    project_id = config.get('shotgun', {}).get('project_id', 0)
    if not project_id:
        log("⚠ ShotGrid project_id가 config.json에 없습니다")
        return 0

    updated_count = 0
    project = {"type": "Project", "id": project_id}

    for asset in assets:
        asset_name = asset.get('name', '')

        # 공용 폴더는 스킵 (Models, forest_proxy 등)
        if asset.get('is_common', False):
            log(f"  ⊘ 공용 폴더 스킵: {asset_name}")
            continue

        try:
            # scene_description으로 Asset 찾기
            sg_asset = sg.find_one(
                "Asset",
                [
                    ["project", "is", project],
                    ["sg_asset_scene_description", "is", asset_name]
                ],
                ["id", "code", "sg_vtool_recent_history"]
            )

            if not sg_asset:
                log(f"  ⚠ ShotGrid에서 찾을 수 없음: {asset_name}")
                continue

            # 기존 히스토리 가져오기
            existing_history = sg_asset.get("sg_vtool_recent_history") or ""

            # 새 히스토리 빌드: |251127(ftp) 데이터 입고
            new_history_line = f"|{ftp_date}(ftp) 데이터 입고"
            if existing_history:
                new_history = f"{new_history_line}\n{existing_history}"
            else:
                new_history = new_history_line

            # ShotGrid 필드 업데이트
            sg.update("Asset", sg_asset["id"], {
                "sg_vtool_recent_history": new_history,
                "sg_vtool_ftp_latest_date": ftp_date,
                "sg_vtool_status_list": "new"
            })

            log(f"  ✓ ShotGrid 업데이트: {sg_asset['code']} → new ({ftp_date})")
            updated_count += 1

        except Exception as e:
            log(f"  ⚠ ShotGrid 업데이트 실패 ({asset_name}): {e}")

    return updated_count


def save_ftp_notification(assets: List[Dict], ftp_date: str) -> str:
    """
    FTP 입고 알림을 JSON 파일로 저장 (툴 시작 시 읽을 수 있도록)

    Args:
        assets: 복사된 에셋 목록
        ftp_date: FTP 날짜

    Returns:
        저장된 파일 경로 (실패 시 빈 문자열)
    """
    MESSAGES_DIR = "/core/log/crondtool/messages"

    try:
        # 디렉토리 생성
        os.makedirs(MESSAGES_DIR, exist_ok=True)

        # 공용 폴더 제외한 에셋 이름 목록
        asset_names = [
            a.get('name', '') for a in assets
            if not a.get('is_common', False)
        ]

        if not asset_names:
            return ""

        # 파일명: ftp_{날짜}_{시간}.json
        timestamp = datetime.now()
        filename = f"ftp_{ftp_date}_{timestamp.strftime('%H%M%S')}.json"
        filepath = os.path.join(MESSAGES_DIR, filename)

        # 알림 데이터
        notification = {
            "type": "ftp_incoming",
            "assets": asset_names,
            "ftp_date": ftp_date,
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "message": f"FTP 입고: {len(asset_names)}개 에셋"
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(notification, f, ensure_ascii=False, indent=2)

        log(f"✓ 알림 파일 저장: {filename}")
        return filepath

    except Exception as e:
        log(f"⚠ 알림 파일 저장 실패: {e}")
        return ""


def send_websocket_notification(assets: List[Dict], ftp_date: str) -> bool:
    """
    WebSocket 서버로 알림 전송 (전체 Tool에 브로드캐스트)

    Args:
        assets: 복사된 에셋 목록
        ftp_date: FTP 날짜

    Endpoint: POST /webhook/shotgun-status (JSON body)
    """
    # config에서 WebSocket 설정 로드
    config = load_config()
    ws_config = config.get('websocket', {})

    if not ws_config.get('enabled', False):
        log("⚠ WebSocket이 비활성화됨")
        return False

    server_url = ws_config.get('server_url', '')
    if not server_url:
        log("⚠ WebSocket server_url이 설정되지 않음")
        return False

    try:
        import urllib.request

        # 공용 폴더 제외한 에셋 이름 목록
        asset_names = [
            a.get('name', '') for a in assets
            if not a.get('is_common', False)
        ]

        if not asset_names:
            log("⚠ 알림 보낼 에셋이 없습니다")
            return False

        # JSON body 형식 (서버의 webhook_broadcast.py 엔드포인트 형식)
        payload = json.dumps({
            "entity_type": "Asset",
            "old_value": "",
            "new_value": "new",
            "assets": asset_names,
            "ftp_date": ftp_date,
            "user": "cron",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }).encode('utf-8')

        request = urllib.request.Request(
            f"{server_url}/webhook/shotgun-status",
            data=payload,
            headers={"Content-Type": "application/json; charset=UTF-8"}
        )

        with urllib.request.urlopen(request, timeout=10) as response:
            if response.status == 200:
                log(f"✓ WebSocket 알림 전송 완료 ({len(asset_names)}개 에셋)")
                return True

    except Exception as e:
        log(f"⚠ WebSocket 알림 전송 실패: {e}")

    return False


def get_ftp_copy_config() -> Dict:
    """FTP 복사 설정 로드"""
    config = load_config()
    ftp_config = config.get('ftp_copy', {})
    return {
        'ftp_root': ftp_config.get('ftp_root', '/show/TPM2/management/data/ftp/X/p46_tpmovie'),
        'xproxy_root': ftp_config.get('xproxy_root', '/show/TPM2/X_proxy/p46_tpmovie/master'),
        'delay_seconds': ftp_config.get('delay_seconds', 600)
    }


def get_assets_to_copy(date: str, dest_root: str = None) -> List[Dict]:
    """복사할 에셋 목록 (전체)

    Args:
        date: 날짜 폴더 (예: 251126)
        dest_root: 복사 대상 루트 경로 (기본: config의 xproxy_root)
    """
    ftp_config = get_ftp_copy_config()
    ftp_root = ftp_config['ftp_root']
    xproxy_root = ftp_config['xproxy_root']

    assets = []
    date_path = os.path.join(ftp_root, date)
    target_root = dest_root or xproxy_root

    if not os.path.exists(date_path):
        return assets

    # {DATE}/{TYPE}/{ASSET}
    for asset_type in ASSET_TYPES:
        type_path = os.path.join(date_path, asset_type)
        if os.path.exists(type_path):
            _scan_folder(type_path, asset_type, assets, target_root, date)

    # {DATE}/master/{TYPE}/{ASSET}
    master_path = os.path.join(date_path, "master")
    if os.path.exists(master_path):
        for asset_type in ASSET_TYPES:
            type_path = os.path.join(master_path, asset_type)
            if os.path.exists(type_path):
                _scan_folder(type_path, asset_type, assets, target_root, date)

    return assets


def get_new_assets_to_copy(date: str, dest_root: str = None) -> List[Dict]:
    """새로 추가된 에셋만 반환 (이미 처리된 에셋 제외)

    Args:
        date: 날짜 폴더 (예: 251126)
        dest_root: 복사 대상 루트 경로

    Returns:
        새로 추가된 에셋 목록
    """
    all_assets = get_assets_to_copy(date, dest_root)
    processed_data = load_processed_assets()
    processed_keys = processed_data.get("processed_assets", {})

    new_assets = []
    for asset in all_assets:
        asset_key = asset.get("asset_key", "")
        if asset_key and asset_key not in processed_keys:
            new_assets.append(asset)

    return new_assets


def _scan_folder(type_path: str, asset_type: str, assets: List[Dict], dest_root: str, date: str = ""):
    """폴더 스캔

    Args:
        type_path: 소스 폴더 경로
        asset_type: 에셋 타입 (ch, bg, pr, cam)
        assets: 에셋 목록 (append됨)
        dest_root: 복사 대상 루트 경로
        date: 날짜 폴더 (에셋 키 생성용)
    """
    try:
        for item in os.listdir(type_path):
            item_path = os.path.join(type_path, item)
            if os.path.isdir(item_path):
                assets.append({
                    "name": item,
                    "type": asset_type,
                    "src": item_path,
                    "dst": os.path.join(dest_root, asset_type, item),
                    "is_common": item in COMMON_FOLDERS,
                    "date": date,
                    "asset_key": get_asset_key(date, asset_type, item)
                })
    except:
        pass


def execute_copy(assets: List[Dict], dry_run: bool = True) -> tuple:
    """복사 실행"""
    success = 0
    fail = 0
    copied_assets = []  # 복사된 에셋 목록

    for asset in assets:
        src = asset["src"]
        dst = asset["dst"]
        asset_key = asset.get("asset_key", "")
        cmd = f"rsync -av --ignore-times '{src}/' '{dst}/'"

        log(f"📁 {asset['name']} ({asset['type']})")
        log(f"   CMD: {cmd}")

        if not dry_run:
            # 실제 복사 실행
            try:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                if result.returncode == 0:
                    log(f"   ✅ 복사 완료")
                    success += 1
                    copied_assets.append(asset)
                    # 에셋 처리 완료로 기록
                    if asset_key:
                        mark_asset_as_processed(asset_key)
                else:
                    log(f"   ❌ 실패: {result.stderr}")
                    fail += 1
            except Exception as e:
                log(f"   ❌ 실패: {e}")
                fail += 1
        else:
            success += 1
            copied_assets.append(asset)

    return success, fail, copied_assets


def format_copy_report(date: str, assets: List[Dict], success: int, fail: int, dest_root: str = None) -> str:
    """복사 리포트 포맷팅 (이메일/알림용)"""
    ftp_config = get_ftp_copy_config()
    xproxy_root = ftp_config['xproxy_root']
    target = dest_root or xproxy_root
    is_test = dest_root and dest_root != xproxy_root

    lines = []
    lines.append("=" * 60)
    if is_test:
        lines.append(f"📦 FTP → 테스트 복사 완료 리포트")
        lines.append(f"⚠️  테스트 대상: {target}")
    else:
        lines.append(f"📦 FTP → X_proxy 복사 완료 리포트")
    lines.append("=" * 60)
    lines.append(f"📅 날짜: {date}")
    lines.append(f"⏰ 완료 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"📊 결과: 성공 {success}개 / 실패 {fail}개")
    lines.append("")
    lines.append("-" * 60)
    lines.append("📋 복사된 에셋 목록")
    lines.append("-" * 60)

    # 타입별 그룹화
    by_type = {}
    for asset in assets:
        t = asset["type"]
        if t not in by_type:
            by_type[t] = []
        by_type[t].append(asset)

    for asset_type in sorted(by_type.keys()):
        type_assets = by_type[asset_type]
        type_label = {"ch": "Character", "bg": "Background", "pr": "Prop", "cam": "Camera"}.get(asset_type, asset_type)
        lines.append(f"\n[{type_label}] - {len(type_assets)}개")

        for asset in type_assets:
            common_tag = " ⭐공용" if asset.get("is_common") else ""
            lines.append(f"  • {asset['name']}{common_tag}")

    lines.append("")
    lines.append("=" * 60)

    return "\n".join(lines)


def main():
    # config에서 기본값 로드
    ftp_config = get_ftp_copy_config()
    default_delay = ftp_config['delay_seconds']
    default_xproxy = ftp_config['xproxy_root']

    parser = argparse.ArgumentParser(description="백그라운드 복사 (대기 후)")
    parser.add_argument("--date", type=str, required=True,
                        help="복사할 날짜 폴더 (예: 251126)")
    parser.add_argument("--delay", type=int, default=None,
                        help=f"대기 시간 초 (기본: config에서 로드)")
    parser.add_argument("--dry-run", action="store_true",
                        help="명령어만 출력 (실제 복사 안함)")
    parser.add_argument("--no-notify", action="store_true",
                        help="완료 알림 안함")
    parser.add_argument("--dest", type=str, default=None,
                        help=f"복사 대상 루트 경로 (기본: config에서 로드)")

    args = parser.parse_args()

    # config 또는 인자값 사용
    delay_seconds = args.delay if args.delay is not None else default_delay
    dest_root = args.dest or default_xproxy
    dest_label = "테스트" if args.dest else "프로덕션"

    # 로그 파일 초기화
    init_log_file(args.date)

    # 현재 처리 중인 날짜 기록 (락 파일 정리용)
    global _current_date
    _current_date = args.date

    log("="*60)
    log("백그라운드 복사 스크립트 시작")
    log(f"  날짜: {args.date}")
    log(f"  대기: {delay_seconds}초 ({delay_seconds // 60}분)")
    log(f"  Dry Run: {args.dry_run}")
    log(f"  대상: {dest_root} ({dest_label})")
    log(f"  로그: {LOG_DIR}/ftp_copy_{args.date}.log")
    log("="*60)

    try:
        # 1. 대기 (FTP 업로드 완료 대기)
        minutes = delay_seconds // 60
        seconds = delay_seconds % 60
        from datetime import timedelta
        expected_end = datetime.now().replace(microsecond=0) + timedelta(seconds=delay_seconds)
        log(f"\n⏳ 대기 시작: {minutes}분 {seconds}초 (예상 완료: {expected_end.strftime('%H:%M:%S')})")
        time.sleep(delay_seconds)
        log("✓ 대기 완료")

        # 2. 에셋 목록 수집 (새로 추가된 에셋만)
        log(f"\n📂 에셋 목록 수집 중...")
        all_assets = get_assets_to_copy(args.date, dest_root=dest_root)
        assets = get_new_assets_to_copy(args.date, dest_root=dest_root)

        if not all_assets:
            log("⚠ FTP에 에셋이 없습니다.")
            return

        if not assets:
            log(f"⚠ 새로 추가된 에셋이 없습니다. (전체 {len(all_assets)}개는 이미 처리됨)")
            return

        log(f"✓ {len(assets)}개 새 에셋 발견 (전체 {len(all_assets)}개 중)")

        # 테스트 모드 확인 (프로덕션 이외의 경로로 복사시)
        is_test = args.dest and args.dest != XPROXY_ROOT

        # 2-1. ShotGrid에서 에셋 등록 여부 확인
        log(f"\n🔍 ShotGrid 등록 여부 확인 중...")
        registered_assets, unregistered_assets = check_assets_in_shotgrid(assets)

        if unregistered_assets:
            log(f"⚠ ShotGrid 미등록 에셋: {len(unregistered_assets)}개 (복사 안 함)")
            for ua in unregistered_assets:
                log(f"   - {ua.get('name', '')} ({ua.get('type', '')})")

            # 미등록 에셋 알림 이메일 발송
            if not args.dry_run and not is_test:
                log(f"\n📧 미등록 에셋 알림 이메일 발송 중...")
                send_unregistered_asset_email(unregistered_assets, args.date)

        if registered_assets:
            log(f"✓ ShotGrid 등록 에셋: {len(registered_assets)}개 (복사 진행)")
        else:
            log("⚠ 복사할 에셋이 없습니다. (모두 ShotGrid 미등록)")

        # 3. 복사 실행 (등록된 에셋만)
        copied_assets = []
        success, fail = 0, 0
        if registered_assets:
            log(f"\n📦 복사 시작...")
            success, fail, copied_assets = execute_copy(registered_assets, dry_run=args.dry_run)

        # 4. 리포트 생성 및 출력
        report = format_copy_report(args.date, copied_assets, success, fail, dest_root=dest_root)
        print("\n" + report)

        # 리포트 파일 저장 (이메일용)
        report_file = os.path.join(SCRIPT_DIR, f"copy_report_{args.date}.txt")
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(report)
            log(f"✓ 리포트 저장: {report_file}")
        except Exception as e:
            log(f"⚠ 리포트 저장 실패: {e}")

        # 5. ShotGrid 필드 업데이트 (프로덕션 모드, 성공한 복사만)
        sg_updated = 0
        if not args.dry_run and not is_test and copied_assets:
            log(f"\n📋 ShotGrid 필드 업데이트 중...")
            sg_updated = update_shotgun_ftp_status(copied_assets, args.date)
            log(f"✓ ShotGrid 업데이트 완료: {sg_updated}개 에셋")

            if sg_updated == 0:
                log("ℹ ShotGrid에 등록되지 않은 에셋입니다. (이메일은 발송됩니다)")

            # 6. WebSocket 알림 전송 (전체 Tool에 브로드캐스트)
            if sg_updated > 0:
                log(f"\n📡 Tool 알림 전송 중...")
                send_websocket_notification(copied_assets, args.date)

            # 6-1. 알림 파일 저장 (툴 시작 시 읽을 수 있도록)
            save_ftp_notification(copied_assets, args.date)

        # 7. Google Chat 알림 전송 (복사된 에셋이 있으면 발송)
        if not args.no_notify and not args.dry_run and not is_test and copied_assets:
            # 간단한 알림 메시지
            asset_list = ", ".join([a['name'] for a in copied_assets[:5]])
            if len(copied_assets) > 5:
                asset_list += f" 외 {len(copied_assets) - 5}개"

            message = (
                f"✅ FTP → X_proxy 복사 완료\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"📅 날짜: {args.date}\n"
                f"📦 에셋: {success}개 완료, {fail}개 실패\n"
                f"📋 목록: {asset_list}"
            )
            send_notification(message)

        # 8. 이메일 발송 (복사된 에셋이 있으면 발송)
        if not args.dry_run and not is_test and copied_assets:
            # 8-1. FTP 스캔 다시 실행 (.asset_index.json 최신화)
            log(f"\n📂 FTP 스캔 업데이트 중...")
            try:
                scan_script = os.path.join(SCRIPT_DIR, "scan_ftp_assets.py")
                result = subprocess.run(
                    ["/usr/bin/python3.11", scan_script, "--quiet", "--date", args.date, "--all"],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                if result.returncode == 0:
                    log("✓ FTP 스캔 업데이트 완료")
                else:
                    log(f"⚠ FTP 스캔 업데이트 실패: {result.stderr}")
            except Exception as e:
                log(f"⚠ FTP 스캔 오류: {e}")

            # 8-2. 복사된 에셋 목록 저장 (이메일용)
            copied_assets_file = os.path.join(SCRIPT_DIR, f".copied_assets_{args.date}.json")
            try:
                # 복사된 에셋 이름 목록 (공용 폴더 포함)
                copied_asset_names = [
                    a.get('name', '') for a in copied_assets
                ]
                with open(copied_assets_file, 'w', encoding='utf-8') as f:
                    json.dump({
                        "date": args.date,
                        "copied_assets": copied_asset_names,
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }, f, indent=2, ensure_ascii=False)
                log(f"✓ 복사된 에셋 목록 저장: {len(copied_asset_names)}개")
            except Exception as e:
                log(f"⚠ 복사된 에셋 목록 저장 실패: {e}")

            # 8-3. 이메일 발송 (복사된 에셋만)
            log(f"\n📧 이메일 리포트 발송 중...")
            try:
                email_script = os.path.join(SCRIPT_DIR, "send_email_report.py")
                result = subprocess.run(
                    ["/usr/bin/python3.11", email_script, "--date", args.date, "--assets-file", copied_assets_file],
                    capture_output=True,
                    text=True,
                    timeout=120
                )
                if result.returncode == 0:
                    log("✓ 이메일 발송 완료")
                else:
                    log(f"⚠ 이메일 발송 실패: {result.stderr}")
            except Exception as e:
                log(f"⚠ 이메일 발송 오류: {e}")

        # 9. 처리 완료 날짜 기록 (.processed_dates) - 복사된 에셋이 있을 때만
        # 개선: 폴더가 충분히 오래되었고 안정화되었을 때만 마킹
        if not args.dry_run and not is_test and copied_assets:
            date_path = os.path.join(FTP_ROOT, args.date)
            try:
                # 폴더의 최종 수정 시간 확인
                import stat
                folder_stat = os.stat(date_path)
                folder_mtime = folder_stat.st_mtime
                current_time = time.time()
                hours_old = (current_time - folder_mtime) / 3600
                
                # 1시간 이상 변경되지 않은 폴더만 완료로 마킹
                if hours_old >= 1:
                    mark_date_as_processed(args.date)
                    log(f"✓ 폴더가 1시간 이상 안정화되어 처리 완료로 마킹: {args.date}")
                else:
                    log(f"ℹ️  폴더가 최근 수정됨 ({hours_old:.1f}시간 전), 완료 마킹 보류: {args.date}")
            except Exception as e:
                log(f"⚠️  폴더 상태 확인 실패, 완료 마킹 보류: {e}")
                # 오류 시에는 안전하게 마킹하지 않음

    finally:
        log("\n🏁 스크립트 종료")
        cleanup_lock_file()
        close_log_file()


if __name__ == "__main__":
    main()
