#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
비정상 폴더 구조 알림 스크립트
.invalid_structure.json 파일을 읽어서 알림 전송
"""

import os
import json
import argparse
from datetime import datetime
from typing import Dict, List, Optional

# 설정 파일 경로
CONFIG_PATH = os.path.expanduser("~/.mayaDataConverter/config.json")

# FTP 루트 경로
FTP_ROOT = "/show/TPM2/management/data/ftp/X/p46_tpmovie"
INVALID_JSON_PATH = os.path.join(FTP_ROOT, ".invalid_structure.json")
NOTIFIED_RECORD_PATH = os.path.join(FTP_ROOT, ".invalid_structure_notified.json")


def load_config() -> Dict:
    """설정 파일 로드"""
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠ 설정 파일 로드 실패: {e}")
    return {}


def load_notified_record() -> Dict:
    """알림 발송 기록 로드"""
    if not os.path.exists(NOTIFIED_RECORD_PATH):
        return {"notified_items": {}}
    
    try:
        with open(NOTIFIED_RECORD_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠ 알림 기록 로드 실패: {e}")
        return {"notified_items": {}}


def save_notified_record(record: Dict):
    """알림 발송 기록 저장"""
    try:
        with open(NOTIFIED_RECORD_PATH, 'w', encoding='utf-8') as f:
            json.dump(record, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"⚠ 알림 기록 저장 실패: {e}")


def generate_item_key(item: Dict) -> str:
    """비정상 구조 항목의 고유 키 생성"""
    date = item.get("date", "")
    folder_name = item.get("folder_name", "")
    folder_type = item.get("folder_type", "")
    contents = sorted(item.get("contents", []))  # 정렬해서 일관성 유지
    contents_str = "|".join(contents)
    
    return f"{date}/{folder_name}#{folder_type}#{contents_str}"


def filter_new_invalid_items(data: Dict, notified_record: Dict) -> Dict:
    """새로운 비정상 구조 항목만 필터링"""
    if not data or "invalid_items" not in data:
        return data
    
    notified_keys = notified_record.get("notified_items", {})
    new_items = []
    
    for item in data["invalid_items"]:
        item_key = generate_item_key(item)
        if item_key not in notified_keys:
            new_items.append(item)
    
    # 새로운 데이터 구조 생성
    filtered_data = data.copy()
    filtered_data["invalid_items"] = new_items
    filtered_data["total_invalid_count"] = len(new_items)
    
    # 날짜별 요약도 업데이트
    if new_items:
        new_summary = {}
        for item in new_items:
            date = item.get("date", "")
            new_summary[date] = new_summary.get(date, 0) + 1
        filtered_data["summary_by_date"] = new_summary
    else:
        filtered_data["summary_by_date"] = {}
    
    return filtered_data


def mark_items_as_notified(items: List[Dict], notified_record: Dict):
    """비정상 구조 항목들을 알림 완료로 마킹"""
    notified_items = notified_record.get("notified_items", {})
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    for item in items:
        item_key = generate_item_key(item)
        notified_items[item_key] = {
            "date": item.get("date", ""),
            "folder_name": item.get("folder_name", ""),
            "folder_type": item.get("folder_type", ""),
            "contents": item.get("contents", []),
            "notified_time": current_time
        }
    
    notified_record["notified_items"] = notified_items
    notified_record["last_updated"] = current_time


def load_invalid_structure() -> Optional[Dict]:
    """비정상 구조 JSON 로드"""
    if not os.path.exists(INVALID_JSON_PATH):
        print(f"⚠ 비정상 구조 JSON 파일이 없습니다: {INVALID_JSON_PATH}")
        return None

    try:
        with open(INVALID_JSON_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠ JSON 로드 실패: {e}")
        return None


def format_message(data: Dict) -> str:
    """알림 메시지 포맷팅"""
    if not data or data.get("total_invalid_count", 0) == 0:
        return ""

    lines = []
    lines.append("⚠️ *FTP 비정상 폴더 구조 감지*")
    lines.append(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    lines.append(f"📅 감지 시간: {data.get('generated_time', 'N/A')}")
    lines.append(f"📊 총 {data.get('total_invalid_count', 0)}개 비정상 폴더")
    lines.append("")

    for item in data.get("invalid_items", []):
        lines.append(f"📁 *{item['date']}/{item['folder_name']}*")
        lines.append(f"   유형: {item['folder_type']}")
        contents = item.get('contents', [])
        if contents:
            contents_str = ", ".join(contents[:5])
            if len(contents) > 5:
                contents_str += f" 외 {len(contents)-5}개"
            lines.append(f"   내용: {contents_str}")
        lines.append(f"   ⚠ {item['message']}")
        lines.append("")

    lines.append(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    lines.append("📝 담당자 확인 필요")

    return "\n".join(lines)


def format_message_simple(data: Dict) -> str:
    """간단한 알림 메시지 포맷팅 (Google Chat용)"""
    if not data or data.get("total_invalid_count", 0) == 0:
        return ""

    lines = []
    lines.append(f"⚠️ FTP 비정상 폴더 구조 감지 ({data.get('total_invalid_count', 0)}개)")

    for item in data.get("invalid_items", []):
        contents = item.get('contents', [])
        contents_str = ", ".join(contents[:3])
        lines.append(f"• {item['date']}/{item['folder_name']}: {contents_str}")

    lines.append("")
    lines.append("규칙에 맞지 않는 폴더 구조 - 복사되지 않음")

    return "\n".join(lines)


def send_google_chat_notification(webhook_url: str, message: str) -> bool:
    """Google Chat으로 알림 전송"""
    try:
        import urllib.request
        import urllib.error

        payload = json.dumps({"text": message}).encode('utf-8')

        request = urllib.request.Request(
            webhook_url,
            data=payload,
            headers={"Content-Type": "application/json; charset=UTF-8"}
        )

        with urllib.request.urlopen(request, timeout=10) as response:
            if response.status == 200:
                print("✓ Google Chat 알림 전송 완료")
                return True
            else:
                print(f"⚠ 알림 전송 실패: HTTP {response.status}")
                return False

    except urllib.error.URLError as e:
        print(f"⚠ 알림 전송 실패: {e}")
        return False
    except Exception as e:
        print(f"⚠ 알림 전송 실패: {e}")
        return False


def print_to_console(data: Dict):
    """콘솔에 출력"""
    message = format_message(data)
    if message:
        print(message)
    else:
        print("✓ 비정상 폴더 구조가 없습니다.")


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(description="비정상 폴더 구조 알림 스크립트")
    parser.add_argument("--send", action="store_true", help="Google Chat으로 알림 전송")
    parser.add_argument("--webhook", type=str, help="Webhook URL (설정 파일 대신 사용)")
    parser.add_argument("--quiet", action="store_true", help="콘솔 출력 최소화")
    parser.add_argument("--check-only", action="store_true", help="새로운 비정상 구조 존재 여부만 확인 (exit code로 반환)")
    parser.add_argument("--force", action="store_true", help="이미 알림을 보낸 항목도 다시 알림")

    args = parser.parse_args()

    # 비정상 구조 JSON 로드
    data = load_invalid_structure()

    if not data:
        if args.check_only:
            exit(0)  # 파일이 없으면 비정상 없음으로 처리
        return

    # 알림 기록 로드
    notified_record = load_notified_record()
    
    # force 모드가 아니면 새로운 항목만 필터링
    if not args.force:
        data = filter_new_invalid_items(data, notified_record)

    invalid_count = data.get("total_invalid_count", 0)

    # 체크 모드 (새로운 비정상 구조만 확인)
    if args.check_only:
        exit(1 if invalid_count > 0 else 0)

    # 새로운 비정상 구조가 없으면 종료
    if invalid_count == 0:
        if not args.quiet:
            print("✓ 새로운 비정상 폴더 구조가 없습니다.")
        return

    # 콘솔 출력
    if not args.quiet:
        print(f"📋 새로운 비정상 폴더 구조 {invalid_count}개 발견:")
        print_to_console(data)

    # 알림 전송
    if args.send:
        webhook_url = args.webhook

        # webhook URL이 없으면 설정 파일에서 로드
        if not webhook_url:
            config = load_config()
            webhook_url = config.get("webhook_url")

        if not webhook_url:
            print("⚠ Webhook URL이 설정되지 않았습니다.")
            print("  --webhook 옵션 또는 ~/.mayaDataConverter/config.json 설정 필요")
            return

        message = format_message_simple(data)
        success = send_google_chat_notification(webhook_url, message)
        
        # 알림 전송 성공시에만 기록 저장
        if success and data["invalid_items"]:
            mark_items_as_notified(data["invalid_items"], notified_record)
            save_notified_record(notified_record)
            if not args.quiet:
                print(f"✓ {len(data['invalid_items'])}개 항목 알림 완료로 기록")


if __name__ == "__main__":
    main()
