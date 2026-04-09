#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shotgun API 인증/세션을 담당하는 서비스"""

import logging
import os
from dataclasses import dataclass
from typing import Optional

try:
    from shotgun_api3 import Shotgun
except ImportError:  # pragma: no cover
    Shotgun = None

logger = logging.getLogger(__name__)


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Shotgun 환경변수가 설정되지 않았습니다: {name}")
    return value


@dataclass
class ShotgunCredentials:
    site: str
    script_name: str
    script_key: str
    proxy: Optional[str] = None


class ShotgunService:
    """Shotgun API에 로그인하고 세션을 유지하는 단일 책임 클래스"""

    # TPM2 프로젝트 기본 ID
    DEFAULT_PROJECT_ID = 2500

    def __init__(self, credentials: Optional[ShotgunCredentials] = None, project_id: int = None):
        if credentials:
            self.credentials = credentials
        else:
            # service_initializer의 get_default_shotgun_credentials() 사용
            from src.services.service_initializer import get_default_shotgun_credentials
            self.credentials = get_default_shotgun_credentials()

        self._shotgun: Optional[Shotgun] = None
        self._project_id: int = project_id or self.DEFAULT_PROJECT_ID

    @property
    def project_id(self) -> int:
        """현재 설정된 프로젝트 ID"""
        return self._project_id

    @project_id.setter
    def project_id(self, value: int):
        """프로젝트 ID 설정"""
        self._project_id = value

    @property
    def project(self) -> dict:
        """프로젝트 dict 반환 (ShotGrid API용)"""
        return {"type": "Project", "id": self._project_id}

    @property
    def base_url(self) -> str:
        site = self.credentials.site
        if site.startswith("https://") or site.startswith("http://"):
            return site.rstrip("/")
        return f"https://{site}.shotgrid.autodesk.com"

    def _load_proxy_settings(self) -> Optional[str]:
        return os.getenv("SHOTGRID_PROXY")

    def login(self) -> Shotgun:
        """Shotgun API client를 생성하여 연결을 초기화합니다."""
        logger.info("-" * 60)
        logger.info("🔍 [shotgun_service.login()] 진입")
        logger.info("-" * 60)

        # STEP 1: shotgun_api3 라이브러리 확인
        logger.info("🔍 [STEP 1] shotgun_api3 라이브러리 import 확인...")
        if Shotgun is None:
            logger.error("❌ Shotgun is None! shotgun_api3 라이브러리가 설치되지 않음")
            raise RuntimeError("shotgun_api3 라이브러리가 설치되어 있어야 합니다")
        logger.info("✓ shotgun_api3.Shotgun 클래스 import 성공")

        # STEP 2: base_url 확인
        logger.info("🔍 [STEP 2] base_url 생성 확인...")
        logger.info(f"  - credentials.site: {self.credentials.site}")
        logger.info(f"  - 계산된 base_url: {self.base_url}")

        # STEP 3: proxy 설정
        logger.info("🔍 [STEP 3] Proxy 설정...")
        proxy_kwargs = {}
        if self.credentials.proxy:
            proxy_kwargs["http_proxy"] = self.credentials.proxy
            logger.info(f"  - http_proxy: {self.credentials.proxy}")
        else:
            logger.info("  - Proxy 없음")

        # STEP 4: Shotgun 객체 생성
        logger.info("🔍 [STEP 4] Shotgun API 객체 생성 중...")
        logger.info(f"  - base_url: {self.base_url}")
        logger.info(f"  - script_name: {self.credentials.script_name}")
        logger.info(f"  - api_key: {self.credentials.script_key[:8]}...{self.credentials.script_key[-4:]}")
        logger.info(f"  - proxy_kwargs: {proxy_kwargs}")

        try:
            self._shotgun = Shotgun(
                self.base_url,
                script_name=self.credentials.script_name,
                api_key=self.credentials.script_key,
                **proxy_kwargs,
            )
            logger.info("✓ Shotgun API 객체 생성 성공!")
        except Exception as e:
            logger.error(f"❌ Shotgun 객체 생성 실패: {type(e).__name__}: {e}")
            raise

        # STEP 5: 연결 확인 (간단한 쿼리)
        logger.info("🔍 [STEP 5] Shotgun 연결 확인 (server_info 조회)...")
        try:
            server_info = self._shotgun.server_info
            logger.info(f"✓ Shotgun 연결 성공! Server version: {server_info.get('version', 'unknown')}")
        except Exception as e:
            logger.error(f"❌ Shotgun 연결 실패: {type(e).__name__}: {e}")
            raise

        logger.info("=" * 60)
        logger.info("✓✓✓ Shotgun 로그인 전체 완료!")
        logger.info("=" * 60)
        return self._shotgun

    def _build_recent_history(
        self,
        existing_history: str,
        ftp_date: str,
        action: str
    ) -> str:
        """
        recent_history 필드를 새로운 형식으로 빌드합니다.

        형식:
        - FTP 입고: 맨 위에 새 줄 추가 "|{날짜}(ftp)데이터입고"
        - X_Proxy: 해당 날짜 줄 찾아서 "->{날짜}(x_proxy)" 추가
        - X_Master: 해당 날짜 줄 찾아서 "->{날짜}(x_master)" 추가

        예시:
        |251108(ftp)데이터입고->251108(x_proxy)->251108(x_master)
        |251107(ftp)데이터입고->251107(x_proxy)->251107(x_master)

        Args:
            existing_history: 기존 history 문자열
            ftp_date: FTP 날짜 (YYMMDD 형식)
            action: "ftp", "x_proxy", "x_master"

        Returns:
            새로 빌드된 history 문자열
        """
        if not ftp_date:
            return existing_history or ""

        lines = existing_history.strip().split('\n') if existing_history and existing_history.strip() else []

        if action == "ftp":
            # FTP 입고: 맨 위에 새 줄 추가
            new_line = f"|{ftp_date}(ftp)데이터입고"
            if lines:
                return f"{new_line}\n" + "\n".join(lines)
            return new_line

        else:  # x_proxy, x_master
            # 해당 날짜로 시작하는 줄 찾아서 뒤에 추가
            new_entry = f"{ftp_date}({action})"
            found = False
            for i, line in enumerate(lines):
                if line.startswith(f"|{ftp_date}"):
                    # 중복 체크: 같은 날짜에 같은 action이 이미 있으면 추가하지 않음
                    if new_entry in line:
                        logger.info(f"  History 중복 스킵: {new_entry} already exists")
                        return "\n".join(lines)  # 변경 없이 반환
                    lines[i] = f"{line}->{new_entry}"
                    found = True
                    break

            if not found and lines:
                # 날짜가 없으면 첫 번째 줄에 추가 (fallback)
                # 중복 체크
                if new_entry in lines[0]:
                    logger.info(f"  History 중복 스킵: {new_entry} already exists")
                    return "\n".join(lines)
                lines[0] = f"{lines[0]}->{new_entry}"

            return "\n".join(lines) if lines else ""

    def update_asset_vtool_fields(
        self,
        asset_code: str,
        status_list: str,
        location_value: str,
        working_date: Optional[str] = None,
        working_proxy_date: Optional[str] = None,
        history_action: Optional[str] = None,
        history_date: Optional[str] = None,
        ftp_latest_date: Optional[str] = None,
    ) -> bool:
        """
        특정 에셋의 VTool 관련 커스텀 필드를 업데이트합니다.

        Args:
            asset_code: Asset 코드
            status_list: VTool 상태 (new, X_PROXY, X_MASTER 등)
            location_value: 현재 위치 (ftp, x_proxy, x_master)
            working_date: X_Master 작업 날짜
            working_proxy_date: X_Proxy 작업 날짜
            history_action: 히스토리 액션 ("ftp", "x_proxy", "x_master")
            history_date: 히스토리 날짜 (YYMMDD)
            ftp_latest_date: FTP 최신 날짜
        """
        try:
            sg = self.session()
            asset = sg.find_one(
                "Asset",
                [
                    ["project", "is", self.project],
                    ["code", "is", asset_code]
                ],
                ["id", "code", "sg_vtool_recent_history"]
            )
            if not asset:
                logger.error(f"Asset 코드 '{asset_code}'을/를 찾을 수 없습니다.")
                return False

            updates = {
                "sg_vtool_status_list": status_list,
                "sg_vtool_current_location": location_value,
            }
            if working_date:
                updates["sg_vtool_current_working_date"] = working_date
            if working_proxy_date:
                updates["sg_vtool_current_working_proxy_date"] = working_proxy_date

            # 새로운 히스토리 로직
            if history_action and history_date:
                existing_history = asset.get("sg_vtool_recent_history") or ""
                new_history = self._build_recent_history(existing_history, history_date, history_action)
                updates["sg_vtool_recent_history"] = new_history
                logger.info(f"  History 업데이트: action={history_action}, date={history_date}")

            if ftp_latest_date:
                updates["sg_vtool_ftp_latest_date"] = ftp_latest_date

            sg.update("Asset", asset.get("id"), updates)
            logger.info(f"✓ Asset {asset_code} VTool 필드 반영: {updates}")
            return True
        except Exception as e:
            logger.error(f"✗ Asset {asset_code} VTool 필드 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return False

    def session(self) -> Shotgun:
        if not self._shotgun:
            raise RuntimeError("Shotgun client가 초기화되지 않았습니다. login()을 먼저 호출하세요.")
        return self._shotgun

    def list_projects(self, filters: Optional[list] = None, fields: Optional[list] = None, limit: int = 100):
        """Shotgun에서 프로젝트 리스트를 조회합니다."""
        sg = self.session()
        filters = filters or []
        fields = fields or ["id", "name", "sg_status"]
        return sg.find("Project", filters, fields, limit=limit)

    def list_assets(self, filters: Optional[list] = None, fields: Optional[list] = None, project: Optional[dict] = None, limit: int = 50):
        """Shotgun에서 Asset 리스트를 조회합니다."""
        sg = self.session()
        filters = filters or []
        if project:
            filters.append(["project", "is", project])
        fields = fields or ["id", "code", "project", "sg_status_list", "sg_asset_type"]
        query_limit = limit if limit > 0 else None
        if query_limit:
            return sg.find("Asset", filters, fields, limit=query_limit)
        return sg.find("Asset", filters, fields)

    def update_asset_convert_status(
        self,
        asset_id: int,
        status: str,
        job_id: Optional[str] = None,
        error_message: Optional[str] = None
    ) -> bool:
        """
        Asset 변환 상태 업데이트

        Args:
            asset_id: Asset ID
            status: 상태 코드 (cmp=완료, hld=실패 등)
            job_id: Tractor Job ID (선택)
            error_message: 에러 메시지 (실패 시)

        Returns:
            bool: 성공 여부

        Custom Fields 필요:
            - sg_convert_status: Text (cmp, ip, hld)
            - sg_tractor_job_id: Text
            - sg_last_convert_date: Date
            - sg_convert_error: Text
        """
        try:
            sg = self.session()

            # 업데이트 데이터 구성
            data = {
                "sg_convert_status": status
            }

            # 완료 시
            if status == "cmp":
                from datetime import datetime
                data["sg_last_convert_date"] = datetime.now()

            # 실패 시
            elif status == "hld":
                if error_message:
                    data["sg_convert_error"] = error_message

            # Job ID
            if job_id:
                data["sg_tractor_job_id"] = job_id

            # 업데이트 실행
            sg.update("Asset", asset_id, data)

            logger.info(f"✓ Asset {asset_id} 상태 업데이트: {status}")
            return True

        except Exception as e:
            logger.error(f"✗ Asset 상태 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return False

    def find_asset_by_code(self, asset_code: str, project: Optional[dict] = None) -> Optional[dict]:
        """
        Asset 코드로 찾기

        Args:
            asset_code: Asset 코드 (예: "bg001")
            project: 프로젝트 dict (예: {"type": "Project", "id": 123})

        Returns:
            Optional[dict]: Asset 정보 또는 None
        """
        try:
            sg = self.session()

            filters = [["code", "is", asset_code]]
            if project:
                filters.append(["project", "is", project])

            fields = [
                "code",
                "sg_asset_type",
                "sg_status_list",
                "sg_convert_status",
                "sg_tractor_job_id",
                "sg_last_convert_date"
            ]

            asset = sg.find_one("Asset", filters, fields)

            return asset

        except Exception as e:
            logger.error(f"✗ Asset 찾기 실패: {e}")
            return None

    def batch_update_convert_status(
        self,
        asset_updates: list[dict]
    ) -> bool:
        """
        여러 Asset 상태 한번에 업데이트

        Args:
            asset_updates: 업데이트 정보 리스트
                [
                    {
                        'asset_id': 1234,
                        'status': 'cmp',
                        'job_id': '12345'
                    },
                    ...
                ]

        Returns:
            bool: 성공 여부
        """
        try:
            sg = self.session()
            from datetime import datetime

            # Batch 요청 구성
            batch_requests = []

            for update in asset_updates:
                asset_id = update['asset_id']
                status = update.get('status', 'cmp')
                job_id = update.get('job_id')

                data = {
                    "sg_convert_status": status
                }

                if status == "cmp":
                    data["sg_last_convert_date"] = datetime.now()

                if job_id:
                    data["sg_tractor_job_id"] = job_id

                batch_requests.append({
                    "request_type": "update",
                    "entity_type": "Asset",
                    "entity_id": asset_id,
                    "data": data
                })

            # Batch 실행
            results = sg.batch(batch_requests)

            logger.info(f"✓ {len(results)}개 Asset 업데이트 완료")
            return True

        except Exception as e:
            logger.error(f"✗ Batch 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return False

    def update_ftp_latest_date(
        self,
        asset_id: int,
        ftp_date: str
    ) -> bool:
        """
        Asset의 FTP 최신 날짜 업데이트

        Args:
            asset_id: Asset ID
            ftp_date: FTP 최신 날짜 (YYMMDD 형식, 예: "251120")

        Returns:
            bool: 성공 여부

        Custom Fields 필요:
            - sg_vtool_ftp_latest_date: Text (YYMMDD)
        """
        try:
            sg = self.session()

            # 업데이트 데이터 구성
            data = {
                "sg_vtool_ftp_latest_date": ftp_date
            }

            # 업데이트 실행
            sg.update("Asset", asset_id, data)

            logger.info(f"✓ Asset {asset_id} FTP 날짜 업데이트: {ftp_date}")
            return True

        except Exception as e:
            logger.error(f"✗ Asset FTP 날짜 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return False

    def batch_update_ftp_latest_dates(
        self,
        asset_updates: list[dict]
    ) -> bool:
        """
        여러 Asset의 FTP 최신 날짜 한번에 업데이트

        Args:
            asset_updates: 업데이트 정보 리스트
                [
                    {
                        'asset_id': 1234,
                        'ftp_date': '251120'
                    },
                    ...
                ]

        Returns:
            bool: 성공 여부
        """
        try:
            sg = self.session()

            # Batch 요청 구성
            batch_requests = []

            for update in asset_updates:
                asset_id = update['asset_id']
                ftp_date = update.get('ftp_date')

                if not ftp_date:
                    continue

                data = {
                    "sg_vtool_ftp_latest_date": ftp_date
                }

                batch_requests.append({
                    "request_type": "update",
                    "entity_type": "Asset",
                    "entity_id": asset_id,
                    "data": data
                })

            # Batch 실행
            results = sg.batch(batch_requests)

            logger.info(f"✓ {len(results)}개 Asset FTP 날짜 업데이트 완료")
            return True

        except Exception as e:
            logger.error(f"✗ Batch FTP 날짜 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return False

    def test_update_status_list(
        self,
        project_id: int = 176,
        new_status: str = "x_master"
    ) -> dict:
        """
        Status List 업데이트 테스트 (Dry Run - 실제 업데이트 안함)

        Args:
            project_id: 프로젝트 ID
            new_status: 설정할 상태 값

        Returns:
            dict: 테스트 결과
        """
        try:
            sg = self.session()

            # 모든 Asset 조회
            project = {"type": "Project", "id": project_id}
            assets = sg.find(
                "Asset",
                [["project", "is", project]],
                ["id", "code", "sg_vtool_status_list"]
            )

            logger.info(f"✓ {len(assets)}개 Asset 조회 완료")

            # 현재 상태 확인
            status_summary = {}
            for asset in assets:
                current_status = asset.get('sg_vtool_status_list')
                status_summary[current_status] = status_summary.get(current_status, 0) + 1

            print("\n=== 현재 Status List 분포 ===")
            for status, count in sorted(status_summary.items()):
                print(f"  {status or '(비어있음)'}: {count}개")

            print(f"\n=== 업데이트 예정 ===")
            print(f"  총 {len(assets)}개 Asset을 '{new_status}'로 변경")
            print(f"\n⚠️  이것은 테스트입니다. 실제 업데이트는 실행되지 않았습니다.")

            return {
                'success': True,
                'total_assets': len(assets),
                'current_status_summary': status_summary,
                'new_status': new_status
            }

        except Exception as e:
            logger.error(f"✗ 테스트 실패: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e)
            }

    def update_single_asset_status(
        self,
        asset_id: int,
        new_status: str = "x_master"
    ) -> bool:
        """
        단일 Asset의 sg_vtool_status_list 업데이트

        Args:
            asset_id: Asset ID
            new_status: 설정할 상태 값

        Returns:
            bool: 성공 여부
        """
        try:
            sg = self.session()

            # 현재 상태 확인
            asset = sg.find_one(
                "Asset",
                [["id", "is", asset_id]],
                ["id", "code", "sg_vtool_status_list"]
            )

            if not asset:
                logger.error(f"Asset ID {asset_id}를 찾을 수 없습니다")
                return False

            current_status = asset.get('sg_vtool_status_list')
            print(f"\n=== 단일 Asset 업데이트 ===")
            print(f"  Asset ID: {asset_id}")
            print(f"  Asset Code: {asset.get('code')}")
            print(f"  현재 상태: {current_status or '(비어있음)'}")
            print(f"  새 상태: {new_status}")

            # 업데이트 실행
            sg.update("Asset", asset_id, {"sg_vtool_status_list": new_status})

            logger.info(f"✓ Asset {asset_id} ({asset.get('code')}) sg_vtool_status_list를 '{new_status}'로 업데이트 완료")
            return True

        except Exception as e:
            logger.error(f"✗ Asset 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return False

    def batch_update_status_list(
        self,
        project_id: int = 176,
        new_status: str = "x_master"
    ) -> bool:
        """
        모든 Asset의 sg_vtool_status_list를 특정 값으로 업데이트

        Args:
            project_id: 프로젝트 ID
            new_status: 설정할 상태 값

        Returns:
            bool: 성공 여부

        Custom Fields 필요:
            - sg_vtool_status_list: List
        """
        try:
            sg = self.session()

            # 모든 Asset 조회
            project = {"type": "Project", "id": project_id}
            assets = sg.find(
                "Asset",
                [["project", "is", project]],
                ["id", "code"]
            )

            logger.info(f"✓ {len(assets)}개 Asset 조회 완료")

            # Batch 요청 구성
            batch_requests = []
            for asset in assets:
                batch_requests.append({
                    "request_type": "update",
                    "entity_type": "Asset",
                    "entity_id": asset['id'],
                    "data": {
                        "sg_vtool_status_list": new_status
                    }
                })

            # Batch 실행
            logger.info(f"업데이트 시작: {len(batch_requests)}개 Asset...")
            results = sg.batch(batch_requests)

            logger.info(f"✓ {len(results)}개 Asset sg_vtool_status_list를 '{new_status}'로 업데이트 완료")
            return True

        except Exception as e:
            logger.error(f"✗ Batch Status List 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return False

    def update_current_working_date_with_ftp_date(
        self,
        asset_id: int,
        ftp_date: str
    ) -> bool:
        """
        Asset의 sg_vtool_current_working_date 필드에 FTP 날짜 업데이트

        Args:
            asset_id: Asset ID
            ftp_date: FTP 날짜 (YYMMDD 형식)

        Returns:
            bool: 성공 여부

        Custom Fields 필요:
            - sg_vtool_current_working_date: Text
        """
        try:
            sg = self.session()

            # 현재 상태 확인
            asset = sg.find_one(
                "Asset",
                [["id", "is", asset_id]],
                ["id", "code", "sg_vtool_current_working_date"]
            )

            if not asset:
                logger.error(f"Asset ID {asset_id}를 찾을 수 없습니다")
                return False

            current_date = asset.get('sg_vtool_current_working_date')
            print(f"\n=== Current Working Date 업데이트 ===")
            print(f"  Asset ID: {asset_id}")
            print(f"  Asset Code: {asset.get('code')}")
            print(f"  현재 Working Date: {current_date or '(비어있음)'}")
            print(f"  새 FTP Date: {ftp_date}")

            # 업데이트 실행
            sg.update("Asset", asset_id, {"sg_vtool_current_working_date": ftp_date})

            logger.info(f"✓ Asset {asset_id} ({asset.get('code')}) sg_vtool_current_working_date를 '{ftp_date}'로 업데이트 완료")
            return True

        except Exception as e:
            logger.error(f"✗ Current Working Date 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return False

    def batch_update_current_working_date_with_ftp_dates(
        self,
        project_id: int = 2500
    ) -> dict:
        """
        모든 Asset의 sg_vtool_current_working_date를 FTP 날짜로 업데이트

        Args:
            project_id: 프로젝트 ID

        Returns:
            dict: 업데이트 결과

        Custom Fields 필요:
            - sg_asset_scene_description: Text (매칭용)
            - sg_vtool_current_working_date: Text (업데이트 대상)
        """
        try:
            import json
            from pathlib import Path

            sg = self.session()

            # FTP 날짜 정보 로드
            print("=== FTP 날짜 정보 로드 ===")
            distribution_file = Path("/show/TPM2/management/data/ftp/X/p46_tpmovie/.asset_distribution.json")

            with open(distribution_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # FTP 에셋 이름 -> 최신 날짜 매핑 생성
            ftp_date_map = {}
            for asset_info in data.get('assets', []):
                asset_name = asset_info.get('asset_name')
                distributions = asset_info.get('distributions', [])
                if asset_name and distributions:
                    ftp_date_map[asset_name] = max(d['date'] for d in distributions)

            print(f"✓ FTP 에셋 {len(ftp_date_map)}개 로드 완료")

            # 모든 Asset 조회
            print("\n=== Asset 조회 ===")
            project = {"type": "Project", "id": project_id}
            assets = sg.find(
                "Asset",
                [["project", "is", project]],
                ["id", "code", "sg_asset_scene_description"]
            )

            print(f"✓ {len(assets)}개 Asset 조회 완료")

            # FTP 날짜와 매칭되는 Asset만 필터링
            print("\n=== FTP 날짜 매칭 ===")
            batch_requests = []
            matched_count = 0
            skipped_count = 0

            for asset in assets:
                scene_desc = asset.get('sg_asset_scene_description')
                if not scene_desc:
                    skipped_count += 1
                    continue

                ftp_date = ftp_date_map.get(scene_desc)
                if not ftp_date:
                    skipped_count += 1
                    continue

                matched_count += 1
                batch_requests.append({
                    "request_type": "update",
                    "entity_type": "Asset",
                    "entity_id": asset['id'],
                    "data": {
                        "sg_vtool_current_working_date": ftp_date
                    }
                })

            print(f"✓ 매칭된 Asset: {matched_count}개")
            print(f"  스킵된 Asset: {skipped_count}개 (SceneDesc 없거나 FTP 매칭 안됨)")

            if batch_requests:
                print(f"\n=== Batch 업데이트 실행 ({len(batch_requests)}개) ===")
                results = sg.batch(batch_requests)
                print(f"✓ {len(results)}개 Asset의 sg_vtool_current_working_date 업데이트 완료")

            return {
                'success': True,
                'total_assets': len(assets),
                'matched_assets': matched_count,
                'updated_assets': len(batch_requests),
                'skipped_assets': skipped_count
            }

        except Exception as e:
            logger.error(f"✗ Batch Current Working Date 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e)
            }

    def batch_update_current_working_proxy_date_with_ftp_dates(
        self,
        project_id: int = 2500
    ) -> dict:
        """
        모든 Asset의 sg_vtool_current_working_proxy_date를 FTP 날짜로 업데이트

        Args:
            project_id: 프로젝트 ID

        Returns:
            dict: 업데이트 결과

        Custom Fields 필요:
            - sg_asset_scene_description: Text (매칭용)
            - sg_vtool_current_working_proxy_date: Text (업데이트 대상)
        """
        try:
            import json
            from pathlib import Path

            sg = self.session()

            # FTP 날짜 정보 로드
            print("=== FTP 날짜 정보 로드 ===")
            distribution_file = Path("/show/TPM2/management/data/ftp/X/p46_tpmovie/.asset_distribution.json")

            with open(distribution_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # FTP 에셋 이름 -> 최신 날짜 매핑 생성
            ftp_date_map = {}
            for asset_info in data.get('assets', []):
                asset_name = asset_info.get('asset_name')
                distributions = asset_info.get('distributions', [])
                if asset_name and distributions:
                    ftp_date_map[asset_name] = max(d['date'] for d in distributions)

            print(f"✓ FTP 에셋 {len(ftp_date_map)}개 로드 완료")

            # 모든 Asset 조회
            print("\n=== Asset 조회 ===")
            project = {"type": "Project", "id": project_id}
            assets = sg.find(
                "Asset",
                [["project", "is", project]],
                ["id", "code", "sg_asset_scene_description"]
            )

            print(f"✓ {len(assets)}개 Asset 조회 완료")

            # FTP 날짜와 매칭되는 Asset만 필터링
            print("\n=== FTP 날짜 매칭 ===")
            batch_requests = []
            matched_count = 0
            skipped_count = 0

            for asset in assets:
                scene_desc = asset.get('sg_asset_scene_description')
                if not scene_desc:
                    skipped_count += 1
                    continue

                ftp_date = ftp_date_map.get(scene_desc)
                if not ftp_date:
                    skipped_count += 1
                    continue

                matched_count += 1
                batch_requests.append({
                    "request_type": "update",
                    "entity_type": "Asset",
                    "entity_id": asset['id'],
                    "data": {
                        "sg_vtool_current_working_proxy_date": ftp_date
                    }
                })

            print(f"✓ 매칭된 Asset: {matched_count}개")
            print(f"  스킵된 Asset: {skipped_count}개 (SceneDesc 없거나 FTP 매칭 안됨)")

            if batch_requests:
                print(f"\n=== Batch 업데이트 실행 ({len(batch_requests)}개) ===")
                results = sg.batch(batch_requests)
                print(f"✓ {len(results)}개 Asset의 sg_vtool_current_working_proxy_date 업데이트 완료")

            return {
                'success': True,
                'total_assets': len(assets),
                'matched_assets': matched_count,
                'updated_assets': len(batch_requests),
                'skipped_assets': skipped_count
            }

        except Exception as e:
            logger.error(f"✗ Batch Current Working Proxy Date 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e)
            }

    def batch_update_ftp_latest_date_with_ftp_dates(
        self,
        project_id: int = 2500
    ) -> dict:
        """
        모든 Asset의 sg_vtool_ftp_latest_date를 FTP 날짜로 업데이트

        Args:
            project_id: 프로젝트 ID

        Returns:
            dict: 업데이트 결과

        Custom Fields 필요:
            - sg_asset_scene_description: Text (매칭용)
            - sg_vtool_ftp_latest_date: Text (업데이트 대상)
        """
        try:
            import json
            from pathlib import Path

            sg = self.session()

            # FTP 날짜 정보 로드
            print("=== FTP 날짜 정보 로드 ===")
            distribution_file = Path("/show/TPM2/management/data/ftp/X/p46_tpmovie/.asset_distribution.json")

            with open(distribution_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # FTP 에셋 이름 -> 최신 날짜 매핑 생성
            ftp_date_map = {}
            for asset_info in data.get('assets', []):
                asset_name = asset_info.get('asset_name')
                distributions = asset_info.get('distributions', [])
                if asset_name and distributions:
                    ftp_date_map[asset_name] = max(d['date'] for d in distributions)

            print(f"✓ FTP 에셋 {len(ftp_date_map)}개 로드 완료")

            # 모든 Asset 조회
            print("\n=== Asset 조회 ===")
            project = {"type": "Project", "id": project_id}
            assets = sg.find(
                "Asset",
                [["project", "is", project]],
                ["id", "code", "sg_asset_scene_description"]
            )

            print(f"✓ {len(assets)}개 Asset 조회 완료")

            # FTP 날짜와 매칭되는 Asset만 필터링
            print("\n=== FTP 날짜 매칭 ===")
            batch_requests = []
            matched_count = 0
            skipped_count = 0

            for asset in assets:
                scene_desc = asset.get('sg_asset_scene_description')
                if not scene_desc:
                    skipped_count += 1
                    continue

                ftp_date = ftp_date_map.get(scene_desc)
                if not ftp_date:
                    skipped_count += 1
                    continue

                matched_count += 1
                batch_requests.append({
                    "request_type": "update",
                    "entity_type": "Asset",
                    "entity_id": asset['id'],
                    "data": {
                        "sg_vtool_ftp_latest_date": ftp_date
                    }
                })

            print(f"✓ 매칭된 Asset: {matched_count}개")
            print(f"  스킵된 Asset: {skipped_count}개 (SceneDesc 없거나 FTP 매칭 안됨)")

            if batch_requests:
                print(f"\n=== Batch 업데이트 실행 ({len(batch_requests)}개) ===")
                results = sg.batch(batch_requests)
                print(f"✓ {len(results)}개 Asset의 sg_vtool_ftp_latest_date 업데이트 완료")

            return {
                'success': True,
                'total_assets': len(assets),
                'matched_assets': matched_count,
                'updated_assets': len(batch_requests),
                'skipped_assets': skipped_count
            }

        except Exception as e:
            logger.error(f"✗ Batch FTP Latest Date 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e)
            }

    def get_asset_vtool_fields(
        self,
        asset_code: str
    ) -> Optional[dict]:
        """
        특정 에셋의 VTool 관련 필드를 조회합니다.

        Args:
            asset_code: Asset 코드

        Returns:
            Optional[dict]: Asset 정보 (sg_vtool_* 필드 포함) 또는 None
        """
        try:
            sg = self.session()
            asset = sg.find_one(
                "Asset",
                [
                    ["project", "is", self.project],
                    ["code", "is", asset_code]
                ],
                [
                    "id",
                    "code",
                    "sg_vtool_status_list",
                    "sg_vtool_current_location",
                    "sg_vtool_current_working_date",
                    "sg_vtool_current_working_proxy_date",
                    "sg_vtool_recent_history",
                    "sg_vtool_ftp_latest_date",
                    "sg_asset_scene_description"
                ]
            )

            if asset:
                logger.info(f"✓ Asset {asset_code} VTool 필드 조회 성공")
            else:
                logger.warning(f"⚠ Asset {asset_code}를 찾을 수 없습니다")

            return asset

        except Exception as e:
            logger.error(f"✗ Asset {asset_code} VTool 필드 조회 실패: {e}")
            import traceback
            traceback.print_exc()
            return None

    def batch_update_current_location(
        self,
        project_id: int = 2500,
        location_value: str = "x_master"
    ) -> dict:
        """
        모든 Asset의 sg_vtool_current_location을 특정 값으로 업데이트

        Args:
            project_id: 프로젝트 ID
            location_value: 설정할 위치 값

        Returns:
            dict: 업데이트 결과

        Custom Fields 필요:
            - sg_vtool_current_location: Text
        """
        try:
            sg = self.session()

            # 모든 Asset 조회
            print("=== Asset 조회 ===")
            project = {"type": "Project", "id": project_id}
            assets = sg.find(
                "Asset",
                [["project", "is", project]],
                ["id", "code"]
            )

            print(f"✓ {len(assets)}개 Asset 조회 완료")

            # Batch 요청 구성
            print(f"\n=== Batch 업데이트 준비 ===")
            batch_requests = []
            for asset in assets:
                batch_requests.append({
                    "request_type": "update",
                    "entity_type": "Asset",
                    "entity_id": asset['id'],
                    "data": {
                        "sg_vtool_current_location": location_value
                    }
                })

            # Batch 실행
            print(f"✓ {len(batch_requests)}개 Asset 업데이트 준비 완료")
            print(f"\n=== Batch 업데이트 실행 ===")
            results = sg.batch(batch_requests)

            print(f"✓ {len(results)}개 Asset의 sg_vtool_current_location을 '{location_value}'로 업데이트 완료")

            return {
                'success': True,
                'total_assets': len(assets),
                'updated_assets': len(results)
            }

        except Exception as e:
            logger.error(f"✗ Batch Current Location 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e)
            }

    def update_assets_without_ftp_data(
        self,
        project_id: int = 2500
    ) -> dict:
        """
        sg_vtool_current_working_date에 값이 없는 Asset들을 찾아서 업데이트:
        - sg_vtool_status_list → "none"
        - sg_vtool_current_location → "" (빈칸)

        Args:
            project_id: 프로젝트 ID

        Returns:
            dict: 업데이트 결과

        Custom Fields 필요:
            - sg_vtool_current_working_date: Text (조건 확인용)
            - sg_vtool_status_list: List (업데이트 대상)
            - sg_vtool_current_location: Text (업데이트 대상)
        """
        try:
            sg = self.session()

            # 모든 Asset 조회 (current_working_date 포함)
            print("=== Asset 조회 ===")
            project = {"type": "Project", "id": project_id}
            assets = sg.find(
                "Asset",
                [["project", "is", project]],
                ["id", "code", "sg_vtool_current_working_date"]
            )

            print(f"✓ {len(assets)}개 Asset 조회 완료")

            # current_working_date가 비어있는 Asset 필터링
            print("\n=== FTP 날짜 없는 Asset 필터링 ===")
            assets_without_ftp = []
            for asset in assets:
                ftp_date = asset.get('sg_vtool_current_working_date')
                if not ftp_date or ftp_date.strip() == "":
                    assets_without_ftp.append(asset)

            print(f"✓ FTP 날짜 없는 Asset: {len(assets_without_ftp)}개")

            if not assets_without_ftp:
                print("  모든 Asset에 FTP 날짜가 있습니다.")
                return {
                    'success': True,
                    'total_assets': len(assets),
                    'without_ftp_date': 0,
                    'updated_assets': 0
                }

            # Batch 요청 구성
            print("\n=== Batch 업데이트 준비 ===")
            batch_requests = []
            for asset in assets_without_ftp:
                batch_requests.append({
                    "request_type": "update",
                    "entity_type": "Asset",
                    "entity_id": asset['id'],
                    "data": {
                        "sg_vtool_status_list": "none",
                        "sg_vtool_current_location": None
                    }
                })

            print(f"✓ {len(batch_requests)}개 Asset 업데이트 준비 완료")
            print(f"  - sg_vtool_status_list → 'none'")
            print(f"  - sg_vtool_current_location → None (비움)")

            # Batch 실행
            print(f"\n=== Batch 업데이트 실행 ===")
            results = sg.batch(batch_requests)

            print(f"✓ {len(results)}개 Asset 업데이트 완료")
            print("\n업데이트된 Asset 목록:")
            for asset in assets_without_ftp[:10]:
                print(f"  - {asset.get('code')}")
            if len(assets_without_ftp) > 10:
                print(f"  ... 외 {len(assets_without_ftp) - 10}개")

            return {
                'success': True,
                'total_assets': len(assets),
                'without_ftp_date': len(assets_without_ftp),
                'updated_assets': len(results),
                'updated_asset_names': [a.get('code') for a in assets_without_ftp]
            }

        except Exception as e:
            logger.error(f"✗ FTP 날짜 없는 Asset 업데이트 실패: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e)
            }

    def get_rig_task_statuses(self, project: Optional[dict] = None) -> dict:
        """
        프로젝트의 모든 Asset에 대한 rig task status를 조회합니다.

        Args:
            project: 프로젝트 dict (예: {"type": "Project", "id": 123})

        Returns:
            dict: {asset_id: rig_status} 매핑
                  rig_status는 Task의 sg_status_list 값 (wtg, ip, fin 등)
        """
        try:
            sg = self.session()

            # 프로젝트 필터
            filters = []
            if project:
                filters.append(["project", "is", project])

            # Asset에 연결된 모든 Task 조회
            filters.append(["entity", "type_is", "Asset"])

            # Task 조회 (step 정보 포함)
            tasks = sg.find(
                "Task",
                filters,
                ["id", "entity", "sg_status_list", "content", "step"]
            )

            # Asset ID -> rig status 매핑 생성
            # step.short_name 또는 content가 'rig'를 포함하는 경우
            rig_statuses = {}
            for task in tasks:
                entity = task.get('entity')
                if not entity or entity.get('type') != 'Asset':
                    continue

                # Step 또는 content로 rig task 판별
                step = task.get('step')
                content = task.get('content', '').lower()
                step_name = ''
                if step:
                    step_name = step.get('name', '').lower()

                # rig task인지 확인 (step name이 'rig' 또는 content에 'rig' 포함)
                is_rig_task = step_name == 'rig' or 'rig' in content

                if is_rig_task:
                    asset_id = entity.get('id')
                    status = task.get('sg_status_list', '-')
                    rig_statuses[asset_id] = status

            logger.info(f"✓ Rig task status 조회 완료: {len(rig_statuses)}개 Asset")
            return rig_statuses

        except Exception as e:
            logger.error(f"✗ Rig task status 조회 실패: {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_lookdev_task_statuses(self, project: Optional[dict] = None) -> dict:
        """
        프로젝트의 모든 Asset에 대한 lookdev task status를 조회합니다.

        Args:
            project: 프로젝트 dict (예: {"type": "Project", "id": 123})

        Returns:
            dict: {asset_id: lookdev_status} 매핑
                  lookdev_status는 Task의 sg_status_list 값 (wtg, ip, fin 등)
        """
        try:
            sg = self.session()

            # 프로젝트 필터
            filters = []
            if project:
                filters.append(["project", "is", project])

            # Asset에 연결된 모든 Task 조회
            filters.append(["entity", "type_is", "Asset"])

            # Task 조회 (step 정보 포함)
            tasks = sg.find(
                "Task",
                filters,
                ["id", "entity", "sg_status_list", "content", "step"]
            )

            # Asset ID -> lookdev status 매핑 생성
            lookdev_statuses = {}
            for task in tasks:
                entity = task.get('entity')
                if not entity or entity.get('type') != 'Asset':
                    continue

                # Step 또는 content로 lookdev task 판별
                step = task.get('step')
                content = task.get('content', '').lower()
                step_name = ''
                if step:
                    step_name = step.get('name', '').lower()

                # lookdev task인지 확인
                is_lookdev_task = step_name == 'lookdev' or 'lookdev' in content

                if is_lookdev_task:
                    asset_id = entity.get('id')
                    status = task.get('sg_status_list', '-')
                    lookdev_statuses[asset_id] = status

            logger.info(f"✓ Lookdev task status 조회 완료: {len(lookdev_statuses)}개 Asset")
            return lookdev_statuses

        except Exception as e:
            logger.error(f"✗ Lookdev task status 조회 실패: {e}")
            import traceback
            traceback.print_exc()
            return {}