# -*- coding: utf-8 -*-
"""
FTP 배포 데이터 서비스
- .asset_distribution.json 데이터 로드 및 캐싱
- 개별 날짜별 .asset_index.json 데이터 조회
- scene_description으로 어셋 검색
"""

from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

# FTP 경로 설정
FTP_ROOT = "/show/TPM2/management/data/ftp/X/p46_tpmovie"
DISTRIBUTION_JSON = os.path.join(FTP_ROOT, ".asset_distribution.json")


class FtpDataService:
    """FTP 배포 데이터를 관리하는 싱글톤 서비스"""

    _instance: Optional["FtpDataService"] = None
    _distribution_data: Optional[Dict] = None
    _asset_index_cache: Dict[str, Dict] = {}  # date -> asset_index data

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls) -> "FtpDataService":
        """싱글톤 인스턴스 반환"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def load_distribution_data(self, force_reload: bool = False) -> Optional[Dict]:
        """배포 데이터 로드 (캐싱됨)"""
        if self._distribution_data is not None and not force_reload:
            return self._distribution_data

        if not os.path.exists(DISTRIBUTION_JSON):
            print(f"⚠ 배포 데이터 없음: {DISTRIBUTION_JSON}")
            return None

        try:
            with open(DISTRIBUTION_JSON, "r", encoding="utf-8") as f:
                self._distribution_data = json.load(f)
            print(f"✓ FTP 배포 데이터 로드: {len(self._distribution_data.get('assets', []))}개 어셋")
            return self._distribution_data
        except Exception as e:
            print(f"✗ 배포 데이터 로드 실패: {e}")
            return None

    def get_asset_distribution(self, scene_description: str) -> Optional[Dict]:
        """
        scene_description으로 어셋 배포 정보 조회

        Returns:
            {
                "asset_name": "tp_b0078ma_e200_flower_garden",
                "asset_type": "bg",
                "distribution_count": 2,
                "distributions": [
                    {"date": "251201", "json_path": "..."},
                    {"date": "251204", "json_path": "..."}
                ]
            }
        """
        if not scene_description:
            return None

        data = self.load_distribution_data()
        if not data:
            return None

        # scene_description으로 매칭 (asset_name == scene_description)
        for asset in data.get("assets", []):
            if asset.get("asset_name") == scene_description:
                return asset

        return None

    def get_asset_detail(self, scene_description: str, date: str) -> Optional[Dict]:
        """
        특정 날짜의 어셋 상세 정보 조회

        Returns:
            {
                "asset_name": "tp_b0078ma_e200_flower_garden",
                "asset_type": "bg",
                "path": "/show/.../251204/bg/tp_b0078ma_e200_flower_garden",
                "maya_files": ["set.mb", "set_dummy.mb"],
                "texture_count": 378,
                "has_sourceimages": true,
                "has_proxy": true,
                "file_size": 8623563849,
                "files": [...]
            }
        """
        if not scene_description or not date:
            return None

        # 캐시 확인
        if date in self._asset_index_cache:
            index_data = self._asset_index_cache[date]
        else:
            # JSON 파일 로드
            json_path = os.path.join(FTP_ROOT, date, ".asset_index.json")
            if not os.path.exists(json_path):
                return None

            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    index_data = json.load(f)
                self._asset_index_cache[date] = index_data
            except Exception as e:
                print(f"⚠ {date} 인덱스 로드 실패: {e}")
                return None

        # 어셋 찾기
        for asset in index_data.get("assets", []):
            if asset.get("asset_name") == scene_description:
                return asset

        return None

    def get_asset_info_summary(self, scene_description: str) -> Dict:
        """
        어셋 정보 요약 (Quick Info 표시용)

        Returns:
            {
                "found": True/False,
                "distribution_count": 2,
                "distribution_dates": ["251201", "251204"],
                "latest_date": "251204",
                "asset_type": "bg",
                "maya_files": ["set.mb"],
                "texture_count": 378,
                "has_sourceimages": True,
                "has_proxy": True,
                "file_size_gb": 8.03
            }
        """
        result = {
            "found": False,
            "distribution_count": 0,
            "distribution_dates": [],
            "latest_date": "-",
            "asset_type": "-",
            "maya_files": [],
            "texture_count": 0,
            "has_sourceimages": False,
            "has_proxy": False,
            "file_size_gb": 0.0,
        }

        if not scene_description:
            return result

        # 배포 정보 조회
        distribution = self.get_asset_distribution(scene_description)
        if not distribution:
            return result

        result["found"] = True
        result["distribution_count"] = distribution.get("distribution_count", 0)
        result["asset_type"] = distribution.get("asset_type", "-")

        # 배포 날짜 추출
        distributions = distribution.get("distributions", [])
        dates = [d.get("date") for d in distributions if d.get("date")]
        result["distribution_dates"] = sorted(dates)

        if dates:
            result["latest_date"] = sorted(dates)[-1]

        # 최신 날짜의 상세 정보 조회
        if result["latest_date"] != "-":
            detail = self.get_asset_detail(scene_description, result["latest_date"])
            if detail:
                result["maya_files"] = detail.get("maya_files", [])
                result["texture_count"] = detail.get("texture_count", 0)
                result["has_sourceimages"] = detail.get("has_sourceimages", False)
                result["has_proxy"] = detail.get("has_proxy", False)
                file_size = detail.get("file_size", 0)
                result["file_size_gb"] = round(file_size / (1024**3), 2) if file_size else 0.0

        return result


# 전역 인스턴스
_ftp_service: Optional[FtpDataService] = None


def get_ftp_data_service() -> FtpDataService:
    """FTP 데이터 서비스 인스턴스 반환"""
    global _ftp_service
    if _ftp_service is None:
        _ftp_service = FtpDataService.get_instance()
    return _ftp_service
