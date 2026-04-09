#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
X_proxy Asset Scanner
/show/TPM2/X_proxy/p46_tpmovie/master 폴더에서 Asset 검색 및 JSON 생성

FTP와 동일한 구조로 Asset 분석:
- bg, cam, ch, pr 폴더 스캔
- .asset_index.json 생성
"""

import os
import re
import json
from dataclasses import dataclass, field
from typing import List, Dict, Tuple
from datetime import datetime
from pathlib import Path


@dataclass
class XProxyAsset:
    """X_proxy Asset 정보"""
    asset_name: str
    asset_type: str  # bg, cam, ch, pr
    asset_path: str
    category: str  # master
    maya_files: List[str] = field(default_factory=list)
    texture_count: int = 0
    has_proxy: bool = False
    file_size: int = 0  # bytes


class XProxyAssetScanner:
    """X_proxy 폴더 Asset 검색"""

    def __init__(self, root_path: str = "/show/TPM2/X_proxy/p46_tpmovie"):
        self.root_path = root_path
        self.master_path = os.path.join(root_path, "master")
        self.assets: List[XProxyAsset] = []

    def scan_all_assets(self) -> List[XProxyAsset]:
        """master 폴더 내 모든 Asset 스캔

        Returns:
            Asset 리스트
        """
        self.assets = []

        if not os.path.exists(self.master_path):
            print(f"⚠ Master 폴더가 없습니다: {self.master_path}")
            return self.assets

        # bg, cam, ch, pr 폴더 스캔
        asset_types = ['bg', 'cam', 'ch', 'pr']

        for asset_type in asset_types:
            type_path = os.path.join(self.master_path, asset_type)

            if not os.path.exists(type_path):
                continue

            self._scan_type_folder(type_path, asset_type)

        return self.assets

    def _scan_type_folder(self, type_path: str, asset_type: str):
        """특정 타입 폴더 스캔 (bg, cam, ch, pr)

        Args:
            type_path: 타입 폴더 경로
            asset_type: Asset 타입
        """
        try:
            items = os.listdir(type_path)
        except PermissionError:
            print(f"⚠ 권한 없음: {type_path}")
            return

        # cam 폴더는 파일이 직접 있을 수 있음
        has_subdirs = any(os.path.isdir(os.path.join(type_path, item)) for item in items)

        if not has_subdirs and asset_type == 'cam':
            # cam 폴더에 파일이 직접 있는 경우
            for item in items:
                if item.endswith(('.mb', '.ma')):
                    asset_name = os.path.splitext(item)[0]
                    asset_info = self._analyze_asset(asset_name, type_path, asset_type, "master")
                    if asset_info:
                        self.assets.append(asset_info)
            return

        # 일반적인 경우: 각 Asset별 서브폴더
        for item in items:
            item_path = os.path.join(type_path, item)

            if os.path.isdir(item_path):
                asset_name = item
                asset_info = self._analyze_asset(asset_name, item_path, asset_type, "master")
                if asset_info:
                    self.assets.append(asset_info)

    def _analyze_asset(self, asset_name: str, asset_path: str, asset_type: str, category: str) -> XProxyAsset:
        """Asset 상세 분석

        Args:
            asset_name: Asset 이름
            asset_path: Asset 경로
            asset_type: Asset 타입
            category: 카테고리 (master)

        Returns:
            Asset 정보 또는 None
        """
        maya_files = []
        texture_count = 0
        has_proxy = False
        total_size = 0

        try:
            # Maya 파일 찾기
            if os.path.isdir(asset_path):
                files = os.listdir(asset_path)
                maya_files = [f for f in files if f.endswith(('.mb', '.ma'))]

                # proxy 확인 (_low_set.mb 등)
                has_proxy = any('_low' in f or '_proxy' in f for f in maya_files)

                # sourceimages 폴더에서 텍스처 카운트
                sourceimages_path = os.path.join(asset_path, "sourceimages")
                if os.path.exists(sourceimages_path):
                    texture_count = self._count_textures(sourceimages_path)

                # 전체 파일 크기 계산
                total_size = self._get_directory_size(asset_path)

            else:
                # cam 같은 경우 파일이 직접 있을 수 있음
                maya_file = asset_name + '.mb'
                if os.path.exists(os.path.join(asset_path, maya_file)):
                    maya_files = [maya_file]
                    total_size = os.path.getsize(os.path.join(asset_path, maya_file))

        except Exception as e:
            print(f"⚠ Asset 분석 실패 ({asset_name}): {e}")
            return None

        # Maya 파일이 없으면 무시
        if not maya_files:
            return None

        return XProxyAsset(
            asset_name=asset_name,
            asset_type=asset_type,
            asset_path=asset_path,
            category=category,
            maya_files=maya_files,
            texture_count=texture_count,
            has_proxy=has_proxy,
            file_size=total_size
        )

    def _count_textures(self, sourceimages_path: str) -> int:
        """sourceimages 폴더의 텍스처 개수 카운트"""
        texture_extensions = {'.jpg', '.jpeg', '.png', '.tif', '.tiff', '.exr', '.tx', '.tga', '.dpx'}
        count = 0

        try:
            for root, dirs, files in os.walk(sourceimages_path):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in texture_extensions):
                        count += 1
        except Exception:
            pass

        return count

    def _get_directory_size(self, path: str) -> int:
        """디렉토리 전체 크기 계산 (bytes)"""
        total_size = 0
        try:
            for root, dirs, files in os.walk(path):
                for file in files:
                    file_path = os.path.join(root, file)
                    if os.path.exists(file_path):
                        total_size += os.path.getsize(file_path)
        except Exception:
            pass
        return total_size

    def _get_asset_files(self, asset_path: str) -> List[Dict]:
        """Asset 폴더의 주요 파일 리스트 생성

        Returns:
            파일 정보 리스트 [{name, date, time, size}, ...]
        """
        files_info = []

        try:
            if not os.path.isdir(asset_path):
                return files_info

            # 루트 폴더의 파일만 (서브폴더 제외)
            items = os.listdir(asset_path)

            for item in items:
                item_path = os.path.join(asset_path, item)

                if os.path.isfile(item_path):
                    stat = os.stat(item_path)
                    mtime = datetime.fromtimestamp(stat.st_mtime)

                    files_info.append({
                        "name": item,
                        "date": mtime.strftime("%Y-%m-%d"),
                        "time": mtime.strftime("%H:%M:%S"),
                        "size": stat.st_size
                    })

            # 파일명으로 정렬
            files_info.sort(key=lambda x: x['name'])

        except Exception as e:
            print(f"⚠ 파일 리스트 생성 실패: {e}")

        return files_info

    def save_master_json(self) -> str:
        """master 폴더의 Asset 데이터를 JSON 파일로 저장

        Returns:
            저장된 JSON 파일 경로
        """
        json_path = os.path.join(self.master_path, ".asset_index.json")

        json_data = {
            "category": "master",
            "scan_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "asset_count": len(self.assets),
            "assets": []
        }

        for asset in self.assets:
            asset_dict = {
                "asset_name": asset.asset_name,
                "asset_type": asset.asset_type,
                "path": asset.asset_path,
                "category": asset.category,
                "maya_files": asset.maya_files,
                "texture_count": asset.texture_count,
                "has_proxy": asset.has_proxy,
                "file_size": asset.file_size,
                "files": self._get_asset_files(asset.asset_path)
            }
            json_data["assets"].append(asset_dict)

        # 파일 저장
        try:
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            print(f"\n✓ Master JSON 저장 완료: {json_path}")
            print(f"  - Asset 개수: {len(self.assets)}")
            return json_path
        except Exception as e:
            print(f"⚠ JSON 저장 실패: {e}")
            return ""

    def print_simple_data(self):
        """간단한 형식으로 Asset 데이터 출력"""
        # 타입별로 그룹화
        by_type = {}
        for asset in self.assets:
            asset_type = asset.asset_type
            if asset_type not in by_type:
                by_type[asset_type] = []
            by_type[asset_type].append(asset)

        print("\n" + "="*80)
        print("[Master 폴더 Asset 현황]")
        print("="*80)

        for asset_type in sorted(by_type.keys()):
            assets_list = by_type[asset_type]
            print(f"\n[{asset_type.upper()}] - {len(assets_list)}개")

            for asset in sorted(assets_list, key=lambda x: x.asset_name):
                size_mb = asset.file_size / (1024 * 1024)
                proxy_mark = " [PROXY]" if asset.has_proxy else ""
                texture_info = f" ({asset.texture_count} textures)" if asset.texture_count > 0 else ""

                print(f"  ├─ {asset.asset_name}{proxy_mark}")
                print(f"  │   크기: {size_mb:.1f} MB{texture_info}")


def main():
    """스크립트 실행"""
    import sys
    import argparse

    parser = argparse.ArgumentParser(description="X_proxy Asset Scanner - X_proxy 폴더에서 Asset 검색")
    parser.add_argument("--save-json", action="store_true", help="master 폴더 JSON 파일 저장")
    parser.add_argument("--quiet", action="store_true", help="간단한 출력만 표시")

    args = parser.parse_args()

    print("="*80)
    print("X_proxy Asset Scanner - v1.0")
    print("="*80)

    scanner = XProxyAssetScanner()

    # 전체 스캔
    assets = scanner.scan_all_assets()

    if not args.quiet:
        scanner.print_simple_data()

    print("\n" + "="*80)
    print(f"✓ 검색 완료: 총 {len(assets)}개 Asset 발견")
    print("="*80)

    # JSON 저장 옵션
    if args.save_json:
        scanner.save_master_json()


if __name__ == "__main__":
    main()
