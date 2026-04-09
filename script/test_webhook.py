#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Webhook 테스트 스크립트
FastAPI Webhook에 테스트 메시지를 전송하여 툴에서 알림이 오는지 확인
"""

import requests
import json
import socket
from datetime import datetime

# FastAPI Webhook URL
WEBHOOK_URL = "http://192.168.10.7:8002/tractor-message"


def test_webhook_notification():
    """Tractor Job 완료 웹훅 테스트"""

    # 현재 hostname 가져오기
    current_user = socket.gethostname()

    # Query 파라미터 구성
    params = {
        "job_id": "TEST_12345",
        "status": "completed",
        "assets": ["bg001", "bg002", "ch001"],
        "submitted_by": current_user,
        "tool_name": "MayaConverter"
    }

    print("=" * 80)
    print("🧪 Webhook 테스트 시작")
    print("=" * 80)
    print(f"Webhook URL: {WEBHOOK_URL}")
    print(f"제출자: {current_user}")
    print(f"\n전송할 파라미터:")
    print(json.dumps(params, indent=2, ensure_ascii=False))
    print("=" * 80)

    try:
        # POST 요청 전송 (Query 파라미터 방식)
        response = requests.post(
            WEBHOOK_URL,
            params=params,
            timeout=5
        )

        print(f"\n✓ 응답 코드: {response.status_code}")
        print(f"✓ 응답 내용: {response.text}")

        if response.status_code == 200:
            print("\n✅ 웹훅 전송 성공!")
            print("📱 MayaConverter 툴에서 알림을 확인하세요.")
        else:
            print(f"\n⚠️  웹훅 전송됨 (응답 코드: {response.status_code})")

    except requests.exceptions.ConnectionError:
        print("\n❌ 연결 실패: FastAPI 서버가 실행 중인지 확인하세요.")
        print(f"   서버 주소: {WEBHOOK_URL}")
    except requests.exceptions.Timeout:
        print("\n❌ 타임아웃: 서버 응답이 없습니다.")
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")

    print("=" * 80)


def test_multiple_assets():
    """여러 에셋 테스트 (4개 이상)"""

    current_user = socket.gethostname()

    params = {
        "job_id": "TEST_99999",
        "status": "DONE",
        "assets": ["bg001", "bg002", "bg003", "ch001", "ch002", "pr001"],
        "submitted_by": current_user,
        "tool_name": "MayaConverter"
    }

    print("\n" + "=" * 80)
    print("🧪 여러 에셋 알림 테스트 (6개)")
    print("=" * 80)

    try:
        response = requests.post(
            WEBHOOK_URL,
            params=params,
            timeout=5
        )

        print(f"✓ 응답 코드: {response.status_code}")
        if response.status_code == 200:
            print("✅ 알림: '외 3개' 표시가 나타나야 합니다.")

    except Exception as e:
        print(f"❌ 오류: {e}")


def test_failed_job():
    """실패한 Job 테스트"""

    current_user = socket.gethostname()

    params = {
        "job_id": "TEST_ERROR",
        "status": "FAILED",
        "assets": ["bg999"],
        "submitted_by": current_user,
        "tool_name": "MayaConverter"
    }

    print("\n" + "=" * 80)
    print("🧪 실패 알림 테스트")
    print("=" * 80)

    try:
        response = requests.post(
            WEBHOOK_URL,
            params=params,
            timeout=5
        )

        print(f"✓ 응답 코드: {response.status_code}")
        if response.status_code == 200:
            print("✅ 알림: 빨간색 에러 알림이 나타나야 합니다.")

    except Exception as e:
        print(f"❌ 오류: {e}")


def test_broadcast_notification():
    """전체 사용자 브로드캐스트 알림 테스트"""

    params = {
        "job_id": "BROADCAST_001",
        "status": "completed",
        "assets": ["system_notice"],
        "submitted_by": "all",  # 전체 브로드캐스트
        "tool_name": "SystemNotice"
    }

    print("\n" + "=" * 80)
    print("📢 전체 브로드캐스트 알림 테스트")
    print("=" * 80)
    print("⚠️  모든 사용자의 MayaConverter 툴에 알림이 표시됩니다!")

    try:
        response = requests.post(
            WEBHOOK_URL,
            params=params,
            timeout=5
        )

        print(f"✓ 응답 코드: {response.status_code}")
        if response.status_code == 200:
            print("✅ 알림: 모든 사용자에게 알림이 전송되었습니다.")

    except Exception as e:
        print(f"❌ 오류: {e}")


if __name__ == "__main__":
    import sys

    print("\n⚠️  주의: MayaConverter 툴이 실행 중이어야 알림을 받을 수 있습니다!")
    print("   FastAPI 서버도 실행 중이어야 합니다.\n")

    # 사용자 확인
    user_input = input("테스트를 시작하시겠습니까? (y/n): ").strip().lower()

    if user_input == 'y':
        # 1. 기본 테스트
        test_webhook_notification()

        # 2. 여러 에셋 테스트
        test_multiple_assets()

        # 3. 실패 알림 테스트
        test_failed_job()

        # 4. 전체 브로드캐스트 테스트
        test_broadcast_notification()

        print("\n" + "=" * 80)
        print("✓ 모든 테스트 완료")
        print("=" * 80)
    else:
        print("\n⏭  테스트 취소됨")
        sys.exit(0)
