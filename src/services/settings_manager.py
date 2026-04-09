#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
설정 관리자 - Google Chat 웹훅 등 앱 설정 저장/로드
설정 파일 위치: ~/.mayaDataConverter/config.json
"""

import json
import os
from pathlib import Path
from typing import Optional


class SettingsManager:
    """앱 설정 관리 클래스"""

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

        # 설정 파일 경로: ~/.mayaDataConverter/config.json
        self.config_dir = Path.home() / ".mayaDataConverter"
        self.config_file = self.config_dir / "config.json"

        # 기본 설정
        self._default_settings = {
            "google_chat_enabled": False,
            "google_chat_webhook_url": "",
            "shake_enabled": True,  # 윈도우 쉐이킹 효과
        }

        # 현재 설정 로드
        self._settings = self._load_settings()

    def _ensure_config_dir(self):
        """설정 디렉토리가 없으면 생성"""
        if not self.config_dir.exists():
            self.config_dir.mkdir(parents=True, exist_ok=True)
            print(f"✓ 설정 디렉토리 생성: {self.config_dir}")

    def _load_settings(self) -> dict:
        """설정 파일에서 설정 로드"""
        if not self.config_file.exists():
            print(f"⚠ 설정 파일 없음, 기본값 사용: {self.config_file}")
            return self._default_settings.copy()

        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                settings = json.load(f)
                # 기본값과 병합 (새 설정 키가 추가된 경우 대비)
                merged = self._default_settings.copy()
                merged.update(settings)
                print(f"✓ 설정 로드 완료: {self.config_file}")
                return merged
        except Exception as e:
            print(f"⚠ 설정 로드 실패: {e}")
            return self._default_settings.copy()

    def save_settings(self) -> bool:
        """현재 설정을 파일에 저장"""
        self._ensure_config_dir()

        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self._settings, f, indent=2, ensure_ascii=False)
            print(f"✓ 설정 저장 완료: {self.config_file}")
            return True
        except Exception as e:
            print(f"⚠ 설정 저장 실패: {e}")
            return False

    # Google Chat 설정 접근자
    @property
    def google_chat_enabled(self) -> bool:
        """Google Chat 알림 활성화 여부"""
        return self._settings.get("google_chat_enabled", False)

    @google_chat_enabled.setter
    def google_chat_enabled(self, value: bool):
        self._settings["google_chat_enabled"] = value

    @property
    def google_chat_webhook_url(self) -> str:
        """Google Chat 웹훅 URL"""
        url = self._settings.get("google_chat_webhook_url", "")
        # 따옴표가 포함되어 있으면 제거
        return url.strip().strip('"').strip("'")

    @google_chat_webhook_url.setter
    def google_chat_webhook_url(self, value: str):
        # 따옴표 및 공백 제거
        cleaned = value.strip().strip('"').strip("'")
        self._settings["google_chat_webhook_url"] = cleaned

    def is_google_chat_configured(self) -> bool:
        """Google Chat이 활성화되고 URL이 설정되었는지 확인"""
        return self.google_chat_enabled and bool(self.google_chat_webhook_url)

    # 쉐이킹 설정
    @property
    def shake_enabled(self) -> bool:
        """윈도우 쉐이킹 효과 활성화 여부"""
        return self._settings.get("shake_enabled", True)

    @shake_enabled.setter
    def shake_enabled(self, value: bool):
        self._settings["shake_enabled"] = value


# 싱글톤 인스턴스 접근 함수
def get_settings_manager() -> SettingsManager:
    """SettingsManager 싱글톤 인스턴스 반환"""
    return SettingsManager()
