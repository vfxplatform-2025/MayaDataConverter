#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
서비스 초기화 모듈
각 외부 서비스(Shotgun, Tractor 등)를 독립적으로 초기화하고 관리
"""

import logging
import os
from typing import Optional

from src.services.shotgun_service import ShotgunCredentials, ShotgunService

logger = logging.getLogger(__name__)


def get_default_shotgun_credentials() -> ShotgunCredentials:
    """
    기본 ShotGrid credentials 반환

    환경변수 또는 기본값을 사용하여 credentials를 생성합니다.
    로그인 정보는 이 함수에서만 관리됩니다.

    Returns:
        ShotgunCredentials: 기본 credentials
    """
    site_value = os.getenv("SHOTGRID_SITE", "https://m83.shotgunstudio.com")
    script_name_value = os.getenv("SHOTGRID_SCRIPT_NAME", "MayaSceneCheckup")
    script_key_value = os.getenv("SHOTGRID_SCRIPT_KEY", "yjwkzgjbspjuth5wg(iggVmym")
    proxy_value = os.getenv("SHOTGRID_PROXY", "192.168.10.15:3128")

    return ShotgunCredentials(
        site=site_value,
        script_name=script_name_value,
        script_key=script_key_value,
        proxy=proxy_value,
    )


class ServiceInitializer:
    """외부 서비스 초기화 및 관리 클래스"""

    # 기본 프로젝트 설정
    DEFAULT_PROJECT_ID = 2500  # TPM2 프로젝트
    DEFAULT_PROJECT_NAME = "TPM2"

    def __init__(self):
        self.shotgun_service: Optional[ShotgunService] = None
        self._shotgun_enabled = True
        self.current_project_id: Optional[int] = self.DEFAULT_PROJECT_ID
        self._asset_cache: Optional[list] = None
        self._asset_cache_fields: Optional[tuple] = None

    def initialize_shotgun(self) -> bool:
        """
        Shotgun 서비스 초기화

        Returns:
            bool: 초기화 성공 여부
        """
        if not self._shotgun_enabled:
            logger.info("Shotgun integration is disabled")
            return False

        try:
            # logger.info("=" * 60)
            # logger.info("🔍 [STEP 1] Shotgun 서비스 초기화 시작")
            # logger.info("=" * 60)

            # Credentials 생성 (get_default_shotgun_credentials 사용)
            # logger.info("🔍 [STEP 2] Credentials 생성 중...")
            creds = get_default_shotgun_credentials()

            # logger.info(f"  - SITE: {creds.site}")
            # logger.info(f"  - SCRIPT_NAME: {creds.script_name}")
            # logger.info(f"  - SCRIPT_KEY: {creds.script_key[:8]}...{creds.script_key[-4:]}")
            # logger.info(f"  - PROXY: {creds.proxy}")
            # logger.info("✓ Credentials 객체 생성 완료")

            # Service 생성
            # logger.info("🔍 [STEP 3] ShotgunService 객체 생성 중...")
            self.shotgun_service = ShotgunService(credentials=creds)
            # logger.info("✓ ShotgunService 객체 생성 완료")

            # 로그인 시도
            # logger.info("🔍 [STEP 4] shotgun_service.login() 호출 시작...")
            shotgun_client = self.shotgun_service.login()
            # logger.info(f"✓ Shotgun 로그인 성공!")
            # logger.info(f"✓ Shotgun client: {shotgun_client}")
            # logger.info("=" * 60)

            return True

        except Exception as exc:
            logger.error("=" * 60)
            logger.error(f"❌ [ERROR] Shotgun 연결 실패!")
            logger.error(f"  에러 타입: {type(exc).__name__}")
            logger.error(f"  에러 메시지: {exc}")
            logger.error("=" * 60)
            import traceback
            traceback.print_exc()

            logger.warning("  Shotgun integration 없이 계속 진행합니다.")
            self.shotgun_service = None
            self._shotgun_enabled = False
            return False

    def get_shotgun_service(self) -> Optional[ShotgunService]:
        """
        Shotgun 서비스 인스턴스 반환

        Returns:
            Optional[ShotgunService]: 초기화된 서비스 또는 None
        """
        return self.shotgun_service

    def is_shotgun_available(self) -> bool:
        """
        Shotgun 서비스 사용 가능 여부 확인

        Returns:
            bool: 사용 가능 여부
        """
        return self.shotgun_service is not None

    def get_current_project(self) -> Optional[dict]:
        """
        현재 설정된 프로젝트 정보 반환

        Returns:
            Optional[dict]: 프로젝트 정보 또는 None
        """
        if self.current_project_id is None:
            return None

        return {"type": "Project", "id": self.current_project_id}

    def set_project(self, project_id: Optional[int]) -> None:
        """
        프로젝트 ID 설정

        Args:
            project_id: 프로젝트 ID (None이면 전체 프로젝트)
        """
        self.current_project_id = project_id
        logger.info(f"프로젝트 설정됨: {project_id}")

    def get_project_from_env(self) -> Optional[dict]:
        """
        환경변수에서 프로젝트 정보 로드 (하위 호환성)

        Returns:
            Optional[dict]: 프로젝트 정보 또는 None
        """
        project_id = os.getenv("SHOTGRID_PROJECT_ID")
        if project_id:
            try:
                env_project_id = int(project_id)
                self.current_project_id = env_project_id
                logger.info(f"환경변수에서 프로젝트 로드: {env_project_id}")
                return {"type": "Project", "id": env_project_id}
            except ValueError:
                logger.warning(f"⚠ SHOTGRID_PROJECT_ID 설정 오류: {project_id}")

        # 환경변수가 없으면 기본값 사용
        return self.get_current_project()

    def get_project_assets(self, fields: Optional[list] = None, limit: int = 0, force_reload: bool = False) -> list:
        """프로젝트 Asset을 캐시해서 반환"""
        if not self.is_shotgun_available():
            return []

        # SHOTGUN_FIELD_SETUP.md에 정의된 모든 커스텀 필드 포함
        default_fields = [
            "code",
            "sg_asset_scene_description",
            "sg_asset_type",
            "sg_vtool_status_list",           # VTool Status (List)
            "sg_vtool_ftp_latest_date",       # FTP Latest Date (Text)
            "sg_vtool_current_working_date",  # Current Working Date (Text)
            "sg_vtool_current_working_proxy_date",  # Current Working Proxy Date (추가됨)
            "sg_vtool_current_location",      # Current Location (Text)
            "sg_vtool_proxy_mtime",           # X_proxy Modify Time (Text)
            "sg_vtool_master_mtime",          # X_master Modify Time (Text)
            "sg_vtool_recent_history",        # Recent History (Text)
        ]
        field_list = tuple(fields or default_fields)
        if self._asset_cache is None or force_reload or self._asset_cache_fields != field_list:
            sg = self.shotgun_service
            project = self.get_project_from_env()
            actual_limit = limit if limit > 0 else 0
            self._asset_cache = sg.list_assets(
                project=project,
                fields=list(field_list),
                limit=actual_limit,
            )
            self._asset_cache_fields = field_list

        return self._asset_cache


# 싱글톤 인스턴스
_service_initializer: Optional[ServiceInitializer] = None


def get_service_initializer() -> ServiceInitializer:
    """
    ServiceInitializer 싱글톤 인스턴스 반환

    Returns:
        ServiceInitializer: 싱글톤 인스턴스
    """
    global _service_initializer
    if _service_initializer is None:
        _service_initializer = ServiceInitializer()
    return _service_initializer
