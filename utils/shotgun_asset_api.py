#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shotgun Asset API
Asset 데이터 조회 및 업데이트를 위한 Shotgun API 래퍼

vtool 커스텀 필드:
- vtool_status_list: List (wip/x_proxy/x_master/wait/none/new)
- vtool_ftp_latest_date: Text (YYMMDD)
- vtool_current_working_date: Text (YYMMDD)
- vtool_current_location: Text (ftp/x_proxy/x_master)
- vtool_proxy_mtime: Text (YYYY-MM-DD HH:MM:SS)
- vtool_master_mtime: Text (YYYY-MM-DD HH:MM:SS)
- vtool_recent_history: Text (간단한 이력 문자열)
"""

import sys
from datetime import datetime
from typing import List, Dict, Optional

from src.services.service_initializer import get_service_initializer
from src.services.shotgun_service import ShotgunService


class ShotgunAssetAPI:
    """Shotgun Asset 관리 API"""

    def __init__(self, service: Optional[ShotgunService] = None):
        if service:
            self.service = service
        else:
            initializer = get_service_initializer()
            if not initializer.initialize_shotgun():
                print("⚠ ShotgunService 초기화 실패: 설정 또는 로그인 확인 필요")
                sys.exit(1)
            self.service = initializer.get_shotgun_service()

        # vtool 커스텀 필드 정의
        self.vtool_fields = [
            "code",  # Asset 이름
            "sg_asset_type",  # Asset 타입
            "sg_vtool_status_list",
            "sg_vtool_ftp_latest_date",
            "sg_vtool_current_working_date",
            "sg_vtool_current_location",
            "sg_vtool_proxy_mtime",
            "sg_vtool_master_mtim",
            "sg_vtool_recent_history"
        ]

    @property
    def sg(self):
        return self.service.session()

    def find_asset_by_name(self, asset_name: str) -> Optional[Dict]:
        """Asset 이름으로 검색

        Args:
            asset_name: Asset 이름 (예: "tp_c0078ma_e200_romi_daily")

        Returns:
            Asset 데이터 딕셔너리 또는 None
        """
        try:
            asset = self.sg.find_one(
                "Asset",
                [["code", "is", asset_name]],
                self.vtool_fields
            )
            return asset
        except Exception as e:
            print(f"⚠ Asset 검색 실패 ({asset_name}): {e}")
            return None

    def find_assets_by_names(self, asset_names: List[str]) -> List[Dict]:
        """여러 Asset을 이름으로 배치 검색

        Args:
            asset_names: Asset 이름 리스트

        Returns:
            Asset 데이터 리스트
        """
        try:
            assets = self.sg.find(
                "Asset",
                [["code", "in", asset_names]],
                self.vtool_fields
            )
            return assets
        except Exception as e:
            print(f"⚠ Asset 배치 검색 실패: {e}")
            return []

    def find_assets_by_status(self, status: str) -> List[Dict]:
        """상태별 Asset 검색

        Args:
            status: 상태 (wip/x_proxy/x_master/wait/none/new)

        Returns:
            Asset 데이터 리스트
        """
        try:
            assets = self.sg.find(
                "Asset",
                [["sg_vtool_status_list", "is", status]],
                self.vtool_fields
            )
            return assets
        except Exception as e:
            print(f"⚠ 상태별 Asset 검색 실패 ({status}): {e}")
            return []

    def find_assets_by_location(self, location: str) -> List[Dict]:
        """위치별 Asset 검색

        Args:
            location: 위치 (ftp/x_proxy/x_master)

        Returns:
            Asset 데이터 리스트
        """
        try:
            assets = self.sg.find(
                "Asset",
                [["sg_vtool_current_location", "is", location]],
                self.vtool_fields
            )
            return assets
        except Exception as e:
            print(f"⚠ 위치별 Asset 검색 실패 ({location}): {e}")
            return []

    def find_assets_with_new_version(self) -> List[Dict]:
        """새 버전이 있는 Asset 검색

        조건: vtool_ftp_latest_date > vtool_current_working_date

        Returns:
            Asset 데이터 리스트
        """
        try:
            # 모든 Asset 조회
            assets = self.sg.find(
                "Asset",
                [],
                self.vtool_fields
            )

            # 필터링: FTP 최신 날짜 > 현재 작업 날짜
            new_version_assets = [
                asset for asset in assets
                if asset.get("sg_vtool_ftp_latest_date") and
                   asset.get("sg_vtool_current_working_date") and
                   asset["sg_vtool_ftp_latest_date"] > asset["sg_vtool_current_working_date"]
            ]

            return new_version_assets
        except Exception as e:
            print(f"⚠ 새 버전 Asset 검색 실패: {e}")
            return []

    def create_asset(self, asset_data: Dict) -> Optional[Dict]:
        """새 Asset 생성

        Args:
            asset_data: Asset 데이터
                {
                    "code": "tp_c0078ma_e200_romi_daily",
                    "sg_asset_type": "Character",
                    "sg_vtool_status_list": "new",
                    "sg_vtool_ftp_latest_date": "251119",
                    "sg_vtool_current_working_date": "251119",
                    "sg_vtool_current_location": "ftp",
                    ...
                }

        Returns:
            생성된 Asset 데이터 또는 None
        """
        try:
            asset = self.sg.create("Asset", asset_data)
            print(f"✓ Asset 생성 완료: {asset_data['code']}")
            return asset
        except Exception as e:
            print(f"⚠ Asset 생성 실패: {e}")
            return None

    def update_asset(self, asset_id: int, update_data: Dict) -> bool:
        """Asset 업데이트

        Args:
            asset_id: Shotgun Asset ID
            update_data: 업데이트할 데이터
                {
                    "sg_vtool_status_list": "wip",
                    "sg_vtool_current_working_date": "251118",
                    "sg_vtool_current_location": "x_proxy",
                    ...
                }

        Returns:
            성공 여부
        """
        try:
            self.sg.update("Asset", asset_id, update_data)
            print(f"✓ Asset 업데이트 완료: ID {asset_id}")
            return True
        except Exception as e:
            print(f"⚠ Asset 업데이트 실패 (ID {asset_id}): {e}")
            return False

    def update_asset_by_name(self, asset_name: str, update_data: Dict) -> bool:
        """Asset 이름으로 업데이트

        Args:
            asset_name: Asset 이름
            update_data: 업데이트할 데이터

        Returns:
            성공 여부
        """
        asset = self.find_asset_by_name(asset_name)
        if not asset:
            print(f"⚠ Asset을 찾을 수 없습니다: {asset_name}")
            return False

        return self.update_asset(asset["id"], update_data)

    def set_status(self, asset_name: str, status: str) -> bool:
        """Asset 상태 변경

        Args:
            asset_name: Asset 이름
            status: 상태 (wip/x_proxy/x_master/wait/none/new)

        Returns:
            성공 여부
        """
        return self.update_asset_by_name(asset_name, {
            "sg_vtool_status_list": status
        })

    def set_location(self, asset_name: str, location: str) -> bool:
        """Asset 위치 변경

        Args:
            asset_name: Asset 이름
            location: 위치 (ftp/x_proxy/x_master)

        Returns:
            성공 여부
        """
        return self.update_asset_by_name(asset_name, {
            "sg_vtool_current_location": location
        })

    def update_ftp_version(self, asset_name: str, ftp_date: str) -> bool:
        """FTP 최신 버전 업데이트

        Args:
            asset_name: Asset 이름
            ftp_date: FTP 날짜 (YYMMDD)

        Returns:
            성공 여부
        """
        # 기존 Asset 조회
        asset = self.find_asset_by_name(asset_name)

        if not asset:
            # Asset이 없으면 새로 생성
            return self.create_asset({
                "code": asset_name,
                "sg_vtool_status_list": "new",
                "sg_vtool_ftp_latest_date": ftp_date,
                "sg_vtool_current_working_date": ftp_date,
                "sg_vtool_current_location": "ftp"
            }) is not None

        # Asset이 있으면 FTP 날짜만 업데이트
        update_data = {
            "sg_vtool_ftp_latest_date": ftp_date
        }

        # 현재 작업 버전보다 최신이면 상태 변경
        current_date = asset.get("sg_vtool_current_working_date", "")
        if ftp_date > current_date:
            update_data["sg_vtool_status_list"] = "new"

        return self.update_asset(asset["id"], update_data)

    def move_to_proxy(self, asset_name: str, source_date: str) -> bool:
        """FTP → X_proxy 복사 후 상태 업데이트

        Args:
            asset_name: Asset 이름
            source_date: 복사한 FTP 날짜 (YYMMDD)

        Returns:
            성공 여부
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return self.update_asset_by_name(asset_name, {
            "sg_vtool_status_list": "wip",
            "sg_vtool_current_working_date": source_date,
            "sg_vtool_current_location": "x_proxy",
            "sg_vtool_proxy_mtime": now,
            "sg_vtool_recent_history": f"{source_date}(ftp) → x_proxy"
        })

    def move_to_master(self, asset_name: str) -> bool:
        """X_proxy → X_master 승인 후 상태 업데이트

        Args:
            asset_name: Asset 이름

        Returns:
            성공 여부
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 현재 작업 날짜 조회
        asset = self.find_asset_by_name(asset_name)
        if not asset:
            print(f"⚠ Asset을 찾을 수 없습니다: {asset_name}")
            return False

        current_date = asset.get("sg_vtool_current_working_date", "")

        return self.update_asset(asset["id"], {
            "sg_vtool_status_list": "x_master",
            "sg_vtool_current_location": "x_master",
            "sg_vtool_master_mtim": now,
            "sg_vtool_recent_history": f"{current_date}(x_proxy) → x_master"
        })

    def get_display_status(self, asset_data: Dict) -> str:
        """UI에 표시할 상태 결정

        우선순위:
        1. FTP에 더 최신 버전 있으면 → NEW
        2. 그 외 → vtool_status_list 그대로

        Args:
            asset_data: Asset 데이터

        Returns:
            표시 상태 (NEW/WIP/FINAL 등)
        """
        ftp_latest = asset_data.get("sg_vtool_ftp_latest_date", "")
        current_working = asset_data.get("sg_vtool_current_working_date", "")

        # FTP에 더 최신 버전이 있으면 NEW
        if ftp_latest and current_working and ftp_latest > current_working:
            return "NEW"

        # 그 외에는 현재 상태
        return asset_data.get("sg_vtool_status_list", "none")

    def print_asset_info(self, asset_data: Dict):
        """Asset 정보 출력

        Args:
            asset_data: Asset 데이터
        """
        print("\n" + "="*80)
        print(f"Asset: {asset_data.get('code', 'N/A')}")
        print("="*80)
        print(f"타입: {asset_data.get('sg_asset_type', 'N/A')}")
        print(f"상태: {asset_data.get('vtool_status_list', 'N/A')}")
        print(f"위치: {asset_data.get('vtool_current_location', 'N/A')}")
        print(f"현재 작업 날짜: {asset_data.get('vtool_current_working_date', 'N/A')}")
        print(f"FTP 최신 날짜: {asset_data.get('vtool_ftp_latest_date', 'N/A')}")
        print(f"X_proxy 수정 시간: {asset_data.get('vtool_proxy_mtime', 'N/A')}")
        print(f"X_master 수정 시간: {asset_data.get('vtool_master_mtime', 'N/A')}")
        print(f"최근 이력: {asset_data.get('vtool_recent_history', 'N/A')}")

        # 최신 버전 확인
        display_status = self.get_display_status(asset_data)
        if display_status == "NEW":
            print("\n⚠️  새 버전이 입고되었습니다!")
            print(f"   현재: {asset_data.get('vtool_current_working_date')}")
            print(f"   최신: {asset_data.get('vtool_ftp_latest_date')}")


def main():
    """사용 예시"""
    import argparse

    parser = argparse.ArgumentParser(description="Shotgun Asset API - vtool 필드 관리")
    parser.add_argument("--find", type=str, help="Asset 이름으로 검색")
    parser.add_argument("--status", type=str, help="상태별 검색 (wip/x_proxy/x_master/wait/none/new)")
    parser.add_argument("--location", type=str, help="위치별 검색 (ftp/x_proxy/x_master)")
    parser.add_argument("--new-versions", action="store_true", help="새 버전이 있는 Asset 검색")
    parser.add_argument("--update-status", nargs=2, metavar=("ASSET_NAME", "STATUS"),
                        help="상태 업데이트 (예: --update-status tp_c0078ma_e200_romi_daily wip)")
    parser.add_argument("--move-to-proxy", nargs=2, metavar=("ASSET_NAME", "DATE"),
                        help="X_proxy로 이동 (예: --move-to-proxy tp_c0078ma_e200_romi_daily 251118)")
    parser.add_argument("--move-to-master", type=str, metavar="ASSET_NAME",
                        help="X_master로 승인 (예: --move-to-master tp_c0078ma_e200_romi_daily)")

    args = parser.parse_args()

    # Shotgun API 초기화
    api = ShotgunAssetAPI()

    # Asset 검색
    if args.find:
        asset = api.find_asset_by_name(args.find)
        if asset:
            api.print_asset_info(asset)
        else:
            print(f"⚠ Asset을 찾을 수 없습니다: {args.find}")

    # 상태별 검색
    elif args.status:
        assets = api.find_assets_by_status(args.status)
        print(f"\n상태 '{args.status}' Asset: {len(assets)}개\n")
        for asset in assets:
            print(f"  - {asset['code']}")

    # 위치별 검색
    elif args.location:
        assets = api.find_assets_by_location(args.location)
        print(f"\n위치 '{args.location}' Asset: {len(assets)}개\n")
        for asset in assets:
            print(f"  - {asset['code']}")

    # 새 버전 검색
    elif args.new_versions:
        assets = api.find_assets_with_new_version()
        print(f"\n새 버전이 있는 Asset: {len(assets)}개\n")
        for asset in assets:
            print(f"  - {asset['code']}")
            print(f"    현재: {asset['vtool_current_working_date']}")
            print(f"    최신: {asset['vtool_ftp_latest_date']}")

    # 상태 업데이트
    elif args.update_status:
        asset_name, status = args.update_status
        if api.set_status(asset_name, status):
            print(f"✓ {asset_name} 상태를 '{status}'로 변경했습니다.")

    # X_proxy로 이동
    elif args.move_to_proxy:
        asset_name, date = args.move_to_proxy
        if api.move_to_proxy(asset_name, date):
            print(f"✓ {asset_name}을 X_proxy로 이동했습니다. (날짜: {date})")

    # X_master로 승인
    elif args.move_to_master:
        if api.move_to_master(args.move_to_master):
            print(f"✓ {args.move_to_master}을 X_master로 승인했습니다.")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
