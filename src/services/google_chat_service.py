#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Google Chat 웹훅 전송 서비스
웹훅 URL로 메시지를 전송하여 Google Chat에 알림을 보냄
"""

import json
import subprocess
from typing import Optional

from src.services.settings_manager import get_settings_manager


class GoogleChatService:
    """Google Chat 웹훅 전송 서비스"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.settings = get_settings_manager()

    def send_message(self, message: str) -> bool:
        """
        Google Chat에 메시지 전송 (curl 사용)

        Args:
            message: 전송할 메시지 내용

        Returns:
            성공 여부 (True/False)
        """
        # 설정 확인
        if not self.settings.is_google_chat_configured():
            print("⚠ Google Chat 알림이 비활성화되어 있거나 URL이 설정되지 않음")
            return False

        webhook_url = self.settings.google_chat_webhook_url
        if not webhook_url:
            print("⚠ Google Chat 웹훅 URL이 설정되지 않음")
            return False

        try:
            # JSON 페이로드 생성
            payload_dict = {"text": message}
            payload_json = json.dumps(payload_dict, ensure_ascii=False)

            # curl 명령어 출력 (디버깅용)
            curl_cmd_display = f'''curl -X POST -H "Content-Type: application/json; charset=UTF-8" -d '{payload_json}' "{webhook_url}"'''
            print(f"\n🔧 [Google Chat] curl 명령어:")
            print(f"{curl_cmd_display}\n")

            # subprocess로 curl 실행
            result = subprocess.run(
                [
                    "curl", "-s", "-X", "POST",
                    "-H", "Content-Type: application/json; charset=UTF-8",
                    "-d", payload_json,
                    "--max-time", "5",
                    webhook_url
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                print(f"✓ Google Chat 메시지 전송 성공: {message[:50]}...")
                print(f"  응답: {result.stdout[:100]}" if result.stdout else "")
                return True
            else:
                print(f"⚠ Google Chat curl 오류 (코드: {result.returncode})")
                print(f"  stderr: {result.stderr}" if result.stderr else "")
                return False

        except subprocess.TimeoutExpired:
            print("⚠ Google Chat 전송 타임아웃 (10초)")
            return False
        except Exception as e:
            print(f"⚠ Google Chat 전송 실패: {e}")
            return False

    def send_job_completion(self, asset_name: str, job_id: str, status: str) -> bool:
        """
        Tractor Job 완료 알림 전송

        Args:
            asset_name: 에셋 이름
            job_id: Job ID 또는 날짜 (예: 251107)
            status: 작업 상태 (X_PROXY, X_MASTER, DONE, FAILED 등)
        """
        # 상태에 따른 표시
        status_lower = status.lower()
        if "proxy" in status_lower:
            location = "X_proxy"
        elif "master" in status_lower:
            location = "X_master"
        else:
            location = status

        # 메시지 형식: [완료] 251107(X_proxy)\n에셋이름
        message = f"[완료] {job_id}({location})\n{asset_name}"
        return self.send_message(message)

    def send_ftp_update(self, file_names: list, timestamp: str) -> bool:
        """
        FTP 파일 업데이트 알림 전송

        Args:
            file_names: 업데이트된 파일 이름 목록
            timestamp: 업데이트 시간
        """
        file_list = ", ".join(file_names[:5])
        if len(file_names) > 5:
            file_list += f" 외 {len(file_names) - 5}개"

        message = f"📂 FTP 파일 업데이트\n시간: {timestamp}\n파일: {file_list}"
        return self.send_message(message)

    def send_xproxy_completion(self, asset_name: str, ftp_date: str, target: str = "X_Proxy") -> bool:
        """
        X_Proxy/X_Master 작업 완료 알림 전송

        Args:
            asset_name: 에셋 이름
            ftp_date: FTP 날짜
            target: 대상 (X_Proxy 또는 X_Master)
        """
        emoji = "🟢" if target.lower() == "x_master" else "🔵"
        message = f"{emoji} {target} 작업 완료: {asset_name} ({ftp_date})"
        return self.send_message(message)


# 싱글톤 인스턴스 접근 함수
def get_google_chat_service() -> GoogleChatService:
    """GoogleChatService 싱글톤 인스턴스 반환"""
    return GoogleChatService()
