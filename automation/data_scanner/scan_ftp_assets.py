#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FTP Asset Scanner - FTP 폴더에서 Asset 검색
날짜별로 쌓인 Asset 데이터를 검색하고 분석
"""

import os
import re
import json
from pathlib import Path
from typing import List, Dict, Tuple
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class AssetInfo:
    """Asset 정보를 담는 데이터 클래스"""
    asset_name: str              # tp_c0078ma_e200_romi_daily
    asset_type: str              # ch, bg, cam, pr
    asset_path: str              # 전체 경로
    date: str                    # 251103
    category: str                # master 또는 직접 배치
    has_maya_file: bool = False
    has_textures: bool = False
    has_sourceimages: bool = False  # sourceimages 폴더 존재 여부
    has_proxy: bool = False
    maya_files: List[str] = field(default_factory=list)
    texture_count: int = 0
    file_size: int = 0


@dataclass
class NestedAssetInfo:
    """공용 폴더 내부 에셋 정보 (Models/Plant/aspidistras 등)"""
    asset_name: str              # aspidistras, Acanthophoenix_crinita
    asset_path: str              # 전체 경로
    relative_path: str           # 공용 폴더 기준 상대 경로 (Plant/aspidistras)
    maya_files: List[str] = field(default_factory=list)
    texture_count: int = 0
    has_sourceimages: bool = False
    file_count: int = 0
    file_size: int = 0
    subdirectories: List['NestedAssetInfo'] = field(default_factory=list)
    is_directory: bool = True


@dataclass
class CommonFolderInfo:
    """공용 폴더 정보 (Models, forest_proxy, town_proxy)"""
    folder_name: str             # Models, forest_proxy, town_proxy
    asset_type: str              # bg
    folder_path: str             # 전체 경로
    date: str                    # 251106
    category: str                # master 또는 direct
    file_size: int = 0
    nested_assets: List[NestedAssetInfo] = field(default_factory=list)


@dataclass
class InvalidStructureInfo:
    """규칙에 맞지 않는 폴더 구조 정보"""
    date: str                    # 251125
    invalid_path: str            # 전체 경로
    folder_name: str             # bg_proxy, unknown_folder 등
    folder_type: str             # unexpected_root_folder, invalid_asset_name 등
    contents: List[str] = field(default_factory=list)  # 하위 폴더/파일 목록
    message: str = "규칙에 맞지 않는 폴더 구조 - 복사되지 않음"
    note: str = "담당자 확인 필요"


class FTPAssetScanner:
    """FTP 폴더 Asset 스캐너"""

    # Asset 이름 패턴 (tp_c0078ma_e200_romi_daily 형식)
    ASSET_PATTERN = re.compile(r'^tp_[bcpr]\d{4}[a-z]{2}_e\d{3}_\w+$')

    # 공용 폴더 이름 목록
    COMMON_FOLDERS = ['Models', 'forest_proxy', 'town_proxy']

    # FTP 루트 경로
    FTP_ROOT = "/show/TPM2/management/data/ftp/X/p46_tpmovie"

    # 허용된 루트 폴더 (날짜 폴더 바로 아래)
    VALID_ROOT_FOLDERS = ['ch', 'bg', 'cam', 'pr', 'master']

    def __init__(self, root_path: str = None):
        self.root_path = root_path or self.FTP_ROOT
        self.assets: List[AssetInfo] = []
        self.common_folders: List[CommonFolderInfo] = []
        self.invalid_items: List[InvalidStructureInfo] = []

    def scan_all_assets(self) -> List[AssetInfo]:
        """모든 날짜 폴더를 검색하여 Asset 목록 생성"""
        self.assets = []
        self.common_folders = []
        self.invalid_items = []

        if not os.path.exists(self.root_path):
            print(f"⚠ FTP 경로가 존재하지 않습니다: {self.root_path}")
            return []

        # 날짜 폴더 목록 가져오기 (251103, 251106 등)
        date_dirs = self._get_date_directories()
        print(f"✓ 검색할 날짜 폴더: {len(date_dirs)}개")

        for date_dir in date_dirs:
            self._scan_date_directory(date_dir)

        print(f"✓ 총 {len(self.assets)}개 Asset 발견")
        print(f"✓ 총 {len(self.common_folders)}개 공용 폴더 발견")
        if self.invalid_items:
            print(f"⚠ 규칙에 맞지 않는 폴더: {len(self.invalid_items)}개")
        return self.assets

    def _get_date_directories(self) -> List[str]:
        """날짜 형식 폴더만 필터링 (251103, 251106 등)"""
        date_dirs = []

        try:
            for item in os.listdir(self.root_path):
                item_path = os.path.join(self.root_path, item)
                # 6자리 숫자 형식 (YYMMDD) 폴더만
                if os.path.isdir(item_path) and re.match(r'^\d{6}$', item):
                    date_dirs.append(item)
        except Exception as e:
            print(f"⚠ 날짜 폴더 검색 실패: {e}")

        return sorted(date_dirs)

    def _scan_date_directory(self, date: str):
        """특정 날짜 폴더 내부 검색

        구조 패턴:
        - 251103/ch/tp_c0078ma_e200_romi_daily/
        - 251106/master/ch/tp_c0078ma_e200_romi_daily/
        - 251107/bg/tp_b0078ma_e200_flower_garden/
        """
        date_path = os.path.join(self.root_path, date)

        # 먼저 비정상 폴더 감지
        self._detect_invalid_folders(date, date_path)

        # 패턴 1: 날짜/master/{type}/asset 구조
        master_path = os.path.join(date_path, "master")
        if os.path.exists(master_path):
            self._scan_category_directory(date, master_path, "master")

        # 패턴 2: 날짜/{type}/asset 직접 구조
        self._scan_category_directory(date, date_path, "direct")

    def _detect_invalid_folders(self, date: str, date_path: str):
        """날짜 폴더 내 규칙에 맞지 않는 폴더 감지"""
        try:
            items = os.listdir(date_path)

            for item in items:
                item_path = os.path.join(date_path, item)

                # 폴더만 검사
                if not os.path.isdir(item_path):
                    continue

                # 허용된 폴더인지 확인
                if item not in self.VALID_ROOT_FOLDERS:
                    # 비정상 폴더 발견
                    contents = []
                    try:
                        contents = os.listdir(item_path)
                    except:
                        pass

                    invalid_info = InvalidStructureInfo(
                        date=date,
                        invalid_path=item_path,
                        folder_name=item,
                        folder_type="unexpected_root_folder",
                        contents=contents[:20],  # 최대 20개만
                        message=f"규칙에 맞지 않는 폴더 구조 - 복사되지 않음",
                        note="담당자 확인 필요"
                    )
                    self.invalid_items.append(invalid_info)
                    print(f"  ⚠ 비정상 폴더 감지: {date}/{item}")

        except Exception as e:
            print(f"⚠ {date_path} 검사 실패: {e}")

    def _scan_category_directory(self, date: str, base_path: str, category: str):
        """카테고리별 디렉토리 검색 (ch, bg, cam, pr)"""

        # Asset 타입 폴더들 (ch, bg, cam, pr 등)
        asset_types = ['ch', 'bg', 'cam', 'pr']

        for asset_type in asset_types:
            type_path = os.path.join(base_path, asset_type)

            if not os.path.exists(type_path):
                continue

            # Asset 폴더들 검색
            try:
                items = os.listdir(type_path)

                # 먼저 직접 Maya 파일이 있는지 확인
                maya_files = [item for item in items if item.endswith(('.mb', '.ma'))]

                if maya_files:
                    # Maya 파일이 직접 있는 경우 - 각 파일을 개별 Asset으로 처리
                    for item in maya_files:
                        # 파일명에서 확장자 제거하여 asset 이름으로 사용
                        asset_name = os.path.splitext(item)[0]
                        asset_info = self._analyze_asset(asset_name, type_path, date, asset_type, category)
                        self.assets.append(asset_info)

                # 하위 Asset 폴더들 검색
                for item in items:
                    item_path = os.path.join(type_path, item)

                    if not os.path.isdir(item_path):
                        continue

                    # 공용 폴더 확인 (Models, forest_proxy, town_proxy)
                    if item in self.COMMON_FOLDERS:
                        common_folder_info = self._scan_common_folder(item, item_path, date, asset_type, category)
                        self.common_folders.append(common_folder_info)
                    # Asset 패턴과 일치하는 경우
                    elif self._is_asset_directory(item):
                        asset_info = self._analyze_asset(item, item_path, date, asset_type, category)
                        self.assets.append(asset_info)
            except Exception as e:
                print(f"⚠ {type_path} 검색 실패: {e}")

    def _is_asset_directory(self, dirname: str) -> bool:
        """Asset 디렉토리인지 확인

        패턴: tp_{type}{id}{variant}_e{episode}_{name}
        예시: tp_c0078ma_e200_romi_daily
        """
        # sourceimages, proxy 같은 하위 폴더 제외
        if dirname in ['sourceimages', 'proxy', 'xgen', 'facial']:
            return False

        return bool(self.ASSET_PATTERN.match(dirname))

    def _analyze_asset(self, asset_name: str, asset_path: str,
                      date: str, asset_type: str, category: str) -> AssetInfo:
        """Asset 폴더 분석"""

        asset_info = AssetInfo(
            asset_name=asset_name,
            asset_type=asset_type,
            asset_path=asset_path,
            date=date,
            category=category
        )

        # Maya 파일 검색
        maya_files = self._find_maya_files(asset_path)
        asset_info.maya_files = maya_files
        asset_info.has_maya_file = len(maya_files) > 0

        # 이미지 파일 검색 (에셋 폴더 전체)
        asset_info.texture_count = self._count_texture_files(asset_path)
        if asset_info.texture_count > 0:
            asset_info.has_textures = True

        # sourceimages 폴더 확인
        sourceimages_path = os.path.join(asset_path, "sourceimages")
        if os.path.exists(sourceimages_path):
            asset_info.has_sourceimages = True

        # 프록시 폴더 확인
        proxy_path = os.path.join(asset_path, "proxy")
        if os.path.exists(proxy_path):
            asset_info.has_proxy = True

        # 파일 크기 계산
        try:
            asset_info.file_size = self._get_directory_size(asset_path)
        except:
            pass

        return asset_info

    def _find_maya_files(self, directory: str) -> List[str]:
        """Maya 파일 (.mb, .ma) 검색"""
        maya_files = []

        try:
            for item in os.listdir(directory):
                if item.endswith(('.mb', '.ma')):
                    maya_files.append(item)
        except:
            pass

        return maya_files

    # 텍스처 파일 확장자 (대소문자 구분 없음)
    TEXTURE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.exr', '.tif', '.tiff', '.tga', '.bmp', '.hdr', '.tx', '.rat', '.pic'}

    def _count_files(self, directory: str) -> int:
        """디렉토리 내 파일 개수"""
        try:
            return len([f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))])
        except:
            return 0

    def _count_texture_files(self, directory: str) -> int:
        """디렉토리 내 텍스처 파일 개수 (대소문자 구분 없음)"""
        count = 0
        try:
            for root, dirs, files in os.walk(directory):
                for f in files:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in self.TEXTURE_EXTENSIONS:
                        count += 1
        except:
            pass
        return count

    def _get_directory_size(self, directory: str) -> int:
        """디렉토리 전체 크기 (bytes)"""
        total_size = 0
        try:
            for dirpath, dirnames, filenames in os.walk(directory):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    if os.path.exists(filepath):
                        total_size += os.path.getsize(filepath)
        except:
            pass
        return total_size

    def _scan_common_folder(self, folder_name: str, folder_path: str,
                           date: str, asset_type: str, category: str) -> CommonFolderInfo:
        """공용 폴더 스캔 (Models, forest_proxy, town_proxy)

        Args:
            folder_name: 공용 폴더 이름 (Models, forest_proxy 등)
            folder_path: 공용 폴더 전체 경로
            date: 날짜 (251106)
            asset_type: bg, ch 등
            category: master 또는 direct

        Returns:
            CommonFolderInfo 객체
        """
        common_folder_info = CommonFolderInfo(
            folder_name=folder_name,
            asset_type=asset_type,
            folder_path=folder_path,
            date=date,
            category=category
        )

        # 전체 크기 계산
        try:
            common_folder_info.file_size = self._get_directory_size(folder_path)
        except:
            pass

        # 하위 에셋들을 재귀적으로 스캔
        common_folder_info.nested_assets = self._scan_nested_assets(folder_path, "")

        return common_folder_info

    def _scan_nested_assets(self, base_path: str, relative_path: str) -> List[NestedAssetInfo]:
        """공용 폴더 내부를 재귀적으로 스캔하여 에셋 정보 수집

        Args:
            base_path: 공용 폴더 루트 경로 (예: .../Models)
            relative_path: 현재 위치의 상대 경로 (예: "Plant" 또는 "tree/Acanthophoenix_crinita")

        Returns:
            NestedAssetInfo 리스트
        """
        nested_assets = []
        current_path = os.path.join(base_path, relative_path) if relative_path else base_path

        try:
            items = os.listdir(current_path)

            for item in items:
                item_path = os.path.join(current_path, item)
                item_relative_path = os.path.join(relative_path, item) if relative_path else item

                if not os.path.isdir(item_path):
                    continue

                # 하위 디렉토리 스캔
                nested_asset_info = NestedAssetInfo(
                    asset_name=item,
                    asset_path=item_path,
                    relative_path=item_relative_path,
                    is_directory=True
                )

                # Maya 파일 검색
                maya_files = self._find_maya_files(item_path)
                nested_asset_info.maya_files = maya_files

                # sourceimages 폴더 확인
                sourceimages_path = os.path.join(item_path, "sourceimages")
                if os.path.exists(sourceimages_path):
                    nested_asset_info.has_sourceimages = True
                    nested_asset_info.texture_count = self._count_texture_files(sourceimages_path)

                # 파일 개수
                nested_asset_info.file_count = self._count_files(item_path)

                # 파일 크기
                try:
                    nested_asset_info.file_size = self._get_directory_size(item_path)
                except:
                    pass

                # 하위 디렉토리가 있으면 재귀적으로 스캔
                sub_items = os.listdir(item_path)
                has_subdirs = any(os.path.isdir(os.path.join(item_path, sub)) for sub in sub_items)

                if has_subdirs:
                    nested_asset_info.subdirectories = self._scan_nested_assets(base_path, item_relative_path)

                nested_assets.append(nested_asset_info)

        except Exception as e:
            print(f"⚠ {current_path} 스캔 실패: {e}")

        return nested_assets

    def print_summary(self):
        """검색 결과 요약 출력"""
        if not self.assets:
            print("발견된 Asset이 없습니다.")
            return

        print("\n" + "="*80)
        print(f"FTP Asset 검색 결과 ({len(self.assets)}개)")
        print("="*80)

        # 날짜별 그룹화
        by_date = {}
        for asset in self.assets:
            if asset.date not in by_date:
                by_date[asset.date] = []
            by_date[asset.date].append(asset)

        for date in sorted(by_date.keys()):
            assets = by_date[date]
            print(f"\n[{date}] - {len(assets)}개 Asset")

            # 타입별 분류
            by_type = {}
            for asset in assets:
                if asset.asset_type not in by_type:
                    by_type[asset.asset_type] = []
                by_type[asset.asset_type].append(asset)

            for asset_type in sorted(by_type.keys()):
                type_assets = by_type[asset_type]
                print(f"  [{asset_type}] {len(type_assets)}개")

                for asset in type_assets[:5]:  # 처음 5개만 표시
                    maya_info = f"Maya: {len(asset.maya_files)}" if asset.has_maya_file else "Maya: -"
                    tex_info = f"Tex: {asset.texture_count}" if asset.has_textures else "Tex: -"
                    proxy_info = "Proxy: ✓" if asset.has_proxy else ""

                    print(f"    • {asset.asset_name}")
                    print(f"      {maya_info} | {tex_info} | {proxy_info}")

                if len(type_assets) > 5:
                    print(f"    ... 외 {len(type_assets) - 5}개")

    def get_assets_by_date(self, date: str) -> List[AssetInfo]:
        """특정 날짜의 Asset만 필터링"""
        return [asset for asset in self.assets if asset.date == date]

    def get_assets_by_type(self, asset_type: str) -> List[AssetInfo]:
        """특정 타입의 Asset만 필터링 (ch, bg, cam, pr)"""
        return [asset for asset in self.assets if asset.asset_type == asset_type]

    def export_to_dict(self) -> List[Dict]:
        """Asset 정보를 딕셔너리 리스트로 변환 (UI 연동용)"""
        result = []
        for asset in self.assets:
            result.append({
                'asset_name': asset.asset_name,
                'asset_type': asset.asset_type,
                'date': asset.date,
                'category': asset.category,
                'path': asset.asset_path,
                'maya_files': len(asset.maya_files),
                'textures': asset.texture_count,
                'has_proxy': asset.has_proxy,
                'size': asset.file_size,
            })
        return result

    def get_simple_data(self) -> Dict[str, Dict[str, List]]:
        """간단한 데이터 추출: 날짜폴더 > 어셋네임 > 파일리스트"""
        result = {}

        for asset in self.assets:
            date = asset.date
            asset_name = asset.asset_name

            # 날짜 폴더 초기화
            if date not in result:
                result[date] = {}

            # 어셋 폴더 내부 파일 리스트 가져오기
            file_list = self._get_asset_files(asset.asset_path)

            result[date][asset_name] = {
                'files': file_list,
                'asset_type': asset.asset_type,
                'path': asset.asset_path
            }

        return result

    def _get_asset_files(self, asset_path: str) -> List[Dict]:
        """Asset 폴더 내부 파일 목록과 날짜 추출"""
        files = []

        try:
            for item in os.listdir(asset_path):
                item_path = os.path.join(asset_path, item)

                # 파일만 추출
                if os.path.isfile(item_path):
                    stat_info = os.stat(item_path)
                    mtime = datetime.fromtimestamp(stat_info.st_mtime)

                    files.append({
                        'name': item,
                        'date': mtime.strftime('%Y-%m-%d'),
                        'time': mtime.strftime('%H:%M:%S'),
                        'size': stat_info.st_size
                    })
        except Exception as e:
            print(f"⚠ {asset_path} 파일 목록 가져오기 실패: {e}")

        return files

    def print_simple_data(self):
        """간단한 데이터 형식으로 출력"""
        data = self.get_simple_data()

        print("\n" + "="*80)
        print("FTP Asset 검색 결과 (간단 형식)")
        print("="*80)

        for date in sorted(data.keys()):
            print(f"\n[날짜폴더: {date}]")

            for asset_name, asset_data in sorted(data[date].items()):
                print(f"  ├─ {asset_name} ({asset_data['asset_type']})")
                print(f"  │   경로: {asset_data['path']}")
                print(f"  │   파일 개수: {len(asset_data['files'])}개")

                # 파일 리스트 (처음 3개만)
                for i, file_info in enumerate(asset_data['files'][:3]):
                    prefix = "├─" if i < min(2, len(asset_data['files']) - 1) else "└─"
                    print(f"  │   {prefix} {file_info['name']}")
                    print(f"  │      날짜: {file_info['date']} {file_info['time']}")

                if len(asset_data['files']) > 3:
                    print(f"  │      ... 외 {len(asset_data['files']) - 3}개")
                print()

    def _nested_asset_to_dict(self, nested_asset: NestedAssetInfo) -> Dict:
        """NestedAssetInfo를 딕셔너리로 변환 (재귀적)"""
        result = {
            "name": nested_asset.asset_name,
            "path": nested_asset.asset_path,
            "relative_path": nested_asset.relative_path,
            "maya_files": nested_asset.maya_files,
            "texture_count": nested_asset.texture_count,
            "has_sourceimages": nested_asset.has_sourceimages,
            "file_count": nested_asset.file_count,
            "file_size": nested_asset.file_size
        }

        # 하위 디렉토리가 있으면 재귀적으로 변환
        if nested_asset.subdirectories:
            result["subdirectories"] = [
                self._nested_asset_to_dict(sub) for sub in nested_asset.subdirectories
            ]

        return result

    def save_date_json(self, date: str, skip_existing: bool = True) -> str:
        """특정 날짜의 Asset 데이터를 JSON 파일로 저장

        Args:
            date: 날짜 폴더명 (예: 251103)
            skip_existing: True이면 이미 JSON 파일이 존재하는 경우 스킵

        Returns:
            저장된 JSON 파일 경로
        """
        # JSON 파일 경로
        date_path = os.path.join(self.root_path, date)
        json_path = os.path.join(date_path, ".asset_index.json")

        # 이미 JSON 파일이 존재하면 스킵
        if skip_existing and os.path.exists(json_path):
            print(f"⊘ {date} 날짜 JSON 이미 존재 - 스킵")
            return json_path

        # 날짜별 Asset 필터링
        date_assets = [asset for asset in self.assets if asset.date == date]
        date_common_folders = [cf for cf in self.common_folders if cf.date == date]

        if not date_assets and not date_common_folders:
            print(f"⚠ {date} 날짜에 Asset이 없습니다.")
            return ""

        # JSON 데이터 구성
        json_data = {
            "date": date,
            "scan_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "asset_count": len(date_assets),
            "common_folder_count": len(date_common_folders),
            "assets": [],
            "common_folders": []
        }

        # Asset 정보 추가
        for asset in date_assets:
            asset_dict = {
                "asset_name": asset.asset_name,
                "asset_type": asset.asset_type,
                "path": asset.asset_path,
                "category": asset.category,
                "maya_files": asset.maya_files,
                "texture_count": asset.texture_count,
                "has_sourceimages": asset.has_sourceimages,
                "has_proxy": asset.has_proxy,
                "file_size": asset.file_size,
                "files": self._get_asset_files(asset.asset_path)
            }
            json_data["assets"].append(asset_dict)

        # 공용 폴더 정보 추가
        for common_folder in date_common_folders:
            common_folder_dict = {
                "folder_name": common_folder.folder_name,
                "asset_type": common_folder.asset_type,
                "path": common_folder.folder_path,
                "category": common_folder.category,
                "file_size": common_folder.file_size,
                "nested_assets": [
                    self._nested_asset_to_dict(nested) for nested in common_folder.nested_assets
                ]
            }
            json_data["common_folders"].append(common_folder_dict)

        # JSON 파일 저장
        try:
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            print(f"✓ JSON 저장 완료: {json_path} ({len(date_assets)}개 Asset, {len(date_common_folders)}개 공용 폴더)")
            return json_path
        except Exception as e:
            print(f"⚠ JSON 저장 실패: {e}")
            return ""

    def save_all_date_jsons(self, skip_existing: bool = True) -> List[str]:
        """모든 날짜별 JSON 파일 저장

        Args:
            skip_existing: True면 기존 JSON 스킵, False면 강제 덮어쓰기

        Returns:
            저장된 JSON 파일 경로 리스트
        """
        saved_files = []

        # 날짜별로 그룹화
        dates = set(asset.date for asset in self.assets)

        print(f"\n{'='*80}")
        print(f"날짜별 JSON 파일 저장 중... ({len(dates)}개 날짜)")
        if not skip_existing:
            print("⚠ 전체 재생성 모드 (--all)")
        print(f"{'='*80}")

        for date in sorted(dates):
            json_path = self.save_date_json(date, skip_existing=skip_existing)
            if json_path:
                saved_files.append(json_path)

        print(f"\n✓ 총 {len(saved_files)}개 JSON 파일 저장 완료")
        return saved_files

    def load_all_jsons(self) -> Dict[str, dict]:
        """모든 날짜별 JSON 파일 로드

        Returns:
            날짜별 JSON 데이터 딕셔너리 {날짜: json_data}
        """
        all_data = {}
        date_dirs = self._get_date_directories()

        for date in date_dirs:
            json_path = os.path.join(self.root_path, date, ".asset_index.json")

            if os.path.exists(json_path):
                try:
                    with open(json_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        all_data[date] = data
                except Exception as e:
                    print(f"⚠ {json_path} 읽기 실패: {e}")

        return all_data

    def analyze_asset_distribution(self) -> Tuple[Dict[str, List[Dict]], Dict[str, Dict]]:
        """Asset별 날짜 배포 현황 분석 (일반 에셋 + 공용 폴더)

        Returns:
            Tuple of:
            - asset_distribution: {asset_name: [{"date": "251103", "json_path": "..."}, ...]}
            - common_folder_distribution: {folder_name: {distributions: [...], nested_assets: {...}}}
        """
        all_jsons = self.load_all_jsons()
        asset_distribution = {}  # {asset_name: [{"date": date, "json_path": path}, ...]}
        common_folder_distribution = {}  # {folder_name: {...}}
        nested_asset_distribution = {}  # {asset_path: [{"date": date, ...}, ...]}

        for date, json_data in all_jsons.items():
            json_path = os.path.join(self.root_path, date, ".asset_index.json")

            # 일반 에셋 처리
            for asset in json_data.get("assets", []):
                asset_name = asset["asset_name"]
                asset_type = asset.get("asset_type", "N/A")

                if asset_name not in asset_distribution:
                    asset_distribution[asset_name] = {
                        "asset_type": asset_type,
                        "dates": []
                    }

                asset_distribution[asset_name]["dates"].append({
                    "date": date,
                    "json_path": json_path
                })

            # 공용 폴더 처리
            for common_folder in json_data.get("common_folders", []):
                folder_name = common_folder["folder_name"]

                if folder_name not in common_folder_distribution:
                    common_folder_distribution[folder_name] = {
                        "folder_name": folder_name,
                        "asset_type": common_folder["asset_type"],
                        "distributions": [],
                        "nested_assets": {}
                    }

                # 공용 폴더 분포 추가
                common_folder_distribution[folder_name]["distributions"].append({
                    "date": date,
                    "path": common_folder["path"],
                    "json_path": json_path,
                    "file_size": common_folder.get("file_size", 0),
                    "nested_asset_count": len(common_folder.get("nested_assets", []))
                })

                # nested_assets 재귀적으로 처리
                self._analyze_nested_assets(
                    common_folder.get("nested_assets", []),
                    folder_name,
                    date,
                    json_path,
                    nested_asset_distribution
                )

        # nested_assets를 common_folder_distribution에 병합
        for folder_name in common_folder_distribution:
            common_folder_distribution[folder_name]["nested_assets"] = {
                asset_path: distributions
                for asset_path, distributions in nested_asset_distribution.items()
                if distributions[0].get("folder_name") == folder_name
            }

        return asset_distribution, common_folder_distribution

    def _analyze_nested_assets(self, nested_assets: List[Dict], folder_name: str,
                               date: str, json_path: str, result: Dict):
        """재귀적으로 nested_assets 분포 분석"""
        for nested_asset in nested_assets:
            asset_path = nested_asset["relative_path"]

            if asset_path not in result:
                result[asset_path] = []

            result[asset_path].append({
                "folder_name": folder_name,
                "asset_name": nested_asset["name"],
                "date": date,
                "full_path": nested_asset["path"],
                "maya_files": nested_asset.get("maya_files", []),
                "file_size": nested_asset.get("file_size", 0),
                "json_path": json_path
            })

            # 하위 디렉토리가 있으면 재귀 호출
            if "subdirectories" in nested_asset:
                self._analyze_nested_assets(
                    nested_asset["subdirectories"],
                    folder_name,
                    date,
                    json_path,
                    result
                )

    def print_asset_distribution(self):
        """Asset별 배포 날짜 현황 출력 (일반 에셋 + 공용 폴더)"""
        distribution, common_folder_dist = self.analyze_asset_distribution()

        print("\n" + "="*80)
        print("Asset별 배포 날짜 현황")
        print("="*80)

        # 배포 날짜가 많은 순으로 정렬
        sorted_assets = sorted(distribution.items(), key=lambda x: len(x[1].get("dates", [])), reverse=True)

        print(f"\n총 {len(sorted_assets)}개 Asset 발견\n")

        for asset_name, asset_info in sorted_assets:
            asset_type = asset_info.get("asset_type", "N/A")
            date_info_list = asset_info.get("dates", [])
            date_count = len(date_info_list)
            dates_str = ", ".join(sorted([info["date"] for info in date_info_list]))

            if date_count > 1:
                print(f"📦 {asset_name} ({asset_type})")
                print(f"   배포 횟수: {date_count}회")
                print(f"   배포 날짜: {dates_str}")
                print()
            else:
                print(f"📦 {asset_name} ({asset_type}) - 1회 ({date_info_list[0]['date'] if date_info_list else 'N/A'})")

        # 공용 폴더 배포 현황
        if common_folder_dist:
            print("\n" + "="*80)
            print("공용 폴더 배포 현황")
            print("="*80 + "\n")

            for folder_name, folder_info in common_folder_dist.items():
                distributions = folder_info["distributions"]
                dates_str = ", ".join(sorted([d["date"] for d in distributions]))

                print(f"📁 {folder_name} ({folder_info['asset_type']})")
                print(f"   배포 횟수: {len(distributions)}회")
                print(f"   배포 날짜: {dates_str}")

                # nested_assets 중 여러 날짜에 배포된 에셋 표시
                multi_date_nested = {
                    path: dists for path, dists in folder_info["nested_assets"].items()
                    if len(dists) > 1
                }

                if multi_date_nested:
                    print(f"   ⚠ 여러 날짜에 업데이트된 내부 에셋: {len(multi_date_nested)}개")
                    for asset_path, dists in list(multi_date_nested.items())[:3]:
                        asset_dates = ", ".join(sorted([d["date"] for d in dists]))
                        print(f"      - {asset_path} ({len(dists)}회: {asset_dates})")
                    if len(multi_date_nested) > 3:
                        print(f"      ... 외 {len(multi_date_nested) - 3}개")
                print()

        # 통계 요약
        print("\n" + "="*80)
        print("통계 요약")
        print("="*80)

        multi_date_assets = [name for name, info in distribution.items() if len(info.get("dates", [])) > 1]
        single_date_assets = [name for name, info in distribution.items() if len(info.get("dates", [])) == 1]

        print(f"✓ 총 Asset 개수: {len(distribution)}")
        print(f"✓ 1회 배포: {len(single_date_assets)}개")
        print(f"✓ 2회 이상 배포: {len(multi_date_assets)}개")
        print(f"✓ 공용 폴더: {len(common_folder_dist)}개")

        if multi_date_assets:
            max_dates = max(len(info.get("dates", [])) for info in distribution.values())
            max_asset = [name for name, info in distribution.items() if len(info.get("dates", [])) == max_dates][0]
            print(f"✓ 최다 배포 Asset: {max_asset} ({max_dates}회)")

    def export_distribution_json(self, output_path: str = None) -> str:
        """Asset 배포 현황을 JSON으로 저장 (일반 에셋 + 공용 폴더)

        Args:
            output_path: 저장 경로 (기본: FTP_ROOT/.asset_distribution.json)

        Returns:
            저장된 파일 경로
        """
        distribution, common_folder_dist = self.analyze_asset_distribution()

        if not output_path:
            output_path = os.path.join(self.root_path, ".asset_distribution.json")

        # JSON 데이터 구성
        export_data = {
            "generated_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_assets": len(distribution),
            "total_common_folders": len(common_folder_dist),
            "multi_date_asset_count": len([d for d in distribution.values() if len(d.get("dates", [])) > 1]),
            "single_date_asset_count": len([d for d in distribution.values() if len(d.get("dates", [])) == 1]),
            "multi_date_common_folder_count": len([f for f in common_folder_dist.values() if len(f["distributions"]) > 1]),
            "single_date_common_folder_count": len([f for f in common_folder_dist.values() if len(f["distributions"]) == 1]),
            "assets": [],
            "common_folders": []
        }

        # 일반 에셋 정보
        for asset_name, asset_info in sorted(distribution.items()):
            asset_type = asset_info.get("asset_type", "N/A")
            date_info_list = asset_info.get("dates", [])

            # 날짜별 정보 구성 (날짜 정렬)
            sorted_date_info = sorted(date_info_list, key=lambda x: x["date"])

            distribution_details = [
                {
                    "date": info["date"],
                    "json_path": info["json_path"]
                }
                for info in sorted_date_info
            ]

            export_data["assets"].append({
                "asset_name": asset_name,
                "asset_type": asset_type,
                "distribution_count": len(date_info_list),
                "distributions": distribution_details
            })

        # 공용 폴더 정보
        for folder_name, folder_info in sorted(common_folder_dist.items()):
            # 날짜별 분포 정렬
            sorted_distributions = sorted(folder_info["distributions"], key=lambda x: x["date"])

            distribution_details = [
                {
                    "date": dist["date"],
                    "path": dist["path"],
                    "json_path": dist["json_path"],
                    "file_size": dist["file_size"],
                    "nested_asset_count": dist["nested_asset_count"]
                }
                for dist in sorted_distributions
            ]

            # nested_assets 중 여러 날짜에 배포된 것만 추출
            multi_date_nested_assets = [
                {
                    "asset_path": asset_path,
                    "asset_name": distributions[0]["asset_name"],
                    "distribution_count": len(distributions),
                    "distributions": [
                        {
                            "date": dist["date"],
                            "full_path": dist["full_path"],
                            "maya_files": dist["maya_files"],
                            "file_size": dist["file_size"]
                        }
                        for dist in sorted(distributions, key=lambda x: x["date"])
                    ]
                }
                for asset_path, distributions in folder_info["nested_assets"].items()
                if len(distributions) > 1
            ]

            export_data["common_folders"].append({
                "folder_name": folder_name,
                "asset_type": folder_info["asset_type"],
                "distribution_count": len(sorted_distributions),
                "distributions": distribution_details,
                "multi_date_nested_assets": multi_date_nested_assets,
                "note": "여러 날짜에 업데이트됨 - 복사 시 병합 필요" if len(sorted_distributions) > 1 else None
            })

        # 파일 저장
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            print(f"\n✓ Asset 배포 현황 JSON 저장: {output_path}")
            print(f"  - 일반 에셋: {len(distribution)}개")
            print(f"  - 공용 폴더: {len(common_folder_dist)}개")
            return output_path
        except Exception as e:
            print(f"⚠ JSON 저장 실패: {e}")
            return ""

    def save_invalid_structure_json(self, output_path: str = None) -> str:
        """규칙에 맞지 않는 폴더 구조를 JSON으로 저장

        Args:
            output_path: 저장 경로 (기본: FTP_ROOT/.invalid_structure.json)

        Returns:
            저장된 파일 경로
        """
        if not output_path:
            output_path = os.path.join(self.root_path, ".invalid_structure.json")

        # JSON 데이터 구성
        export_data = {
            "generated_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_invalid_count": len(self.invalid_items),
            "invalid_items": []
        }

        # 날짜별로 그룹화
        by_date = {}
        for item in self.invalid_items:
            if item.date not in by_date:
                by_date[item.date] = []
            by_date[item.date].append(item)

        # 비정상 항목 추가
        for item in self.invalid_items:
            export_data["invalid_items"].append({
                "date": item.date,
                "invalid_path": item.invalid_path,
                "folder_name": item.folder_name,
                "folder_type": item.folder_type,
                "contents": item.contents,
                "message": item.message,
                "note": item.note
            })

        # 날짜별 요약 추가
        export_data["summary_by_date"] = {
            date: len(items) for date, items in by_date.items()
        }

        # 파일 저장
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            print(f"\n✓ 비정상 구조 JSON 저장: {output_path}")
            print(f"  - 총 {len(self.invalid_items)}개 비정상 폴더")
            return output_path
        except Exception as e:
            print(f"⚠ JSON 저장 실패: {e}")
            return ""

    def print_invalid_structure_summary(self):
        """비정상 폴더 구조 요약 출력"""
        if not self.invalid_items:
            print("\n✓ 규칙에 맞지 않는 폴더가 없습니다.")
            return

        print("\n" + "="*80)
        print(f"⚠ 규칙에 맞지 않는 폴더 구조 ({len(self.invalid_items)}개)")
        print("="*80)

        for item in self.invalid_items:
            print(f"\n📁 {item.date}/{item.folder_name}")
            print(f"   경로: {item.invalid_path}")
            print(f"   유형: {item.folder_type}")
            print(f"   내용: {', '.join(item.contents[:5])}" +
                  (f" 외 {len(item.contents)-5}개" if len(item.contents) > 5 else ""))
            print(f"   ⚠ {item.message}")


def run_lowercase_conversion(target_path: str, quiet: bool = False) -> bool:
    """확장자 소문자 변환 스크립트 실행

    Args:
        target_path: 변환 대상 디렉토리 경로
        quiet: True면 출력 억제

    Returns:
        성공 여부
    """
    import subprocess

    # 프로젝트 내부 스크립트 사용
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    LOWERCASE_SCRIPT = os.path.join(SCRIPT_DIR, "lowercase_extensions.sh")

    if not os.path.exists(LOWERCASE_SCRIPT):
        if not quiet:
            print(f"⚠ 소문자 변환 스크립트가 없습니다: {LOWERCASE_SCRIPT}")
        return False

    if not os.path.isdir(target_path):
        if not quiet:
            print(f"⚠ 대상 디렉토리가 없습니다: {target_path}")
        return False

    try:
        # -r 옵션으로 실제 변경 실행
        result = subprocess.run(
            [LOWERCASE_SCRIPT, target_path, "-r"],
            capture_output=True,
            text=True
        )

        if not quiet and result.stdout:
            # 변환된 파일이 있으면 출력
            lines = result.stdout.strip().split('\n')
            converted_count = sum(1 for line in lines if '변경 완료' in line)
            if converted_count > 0:
                print(f"✓ 확장자 소문자 변환: {converted_count}개 파일")

        return result.returncode == 0
    except Exception as e:
        if not quiet:
            print(f"⚠ 소문자 변환 실패: {e}")
        return False


def main():
    """스크립트 실행"""
    import sys
    import argparse

    parser = argparse.ArgumentParser(description="FTP Asset Scanner - FTP 폴더에서 Asset 검색")
    parser.add_argument("--save-json", action="store_true", help="모든 날짜의 JSON 파일 저장")
    parser.add_argument("--date", type=str, help="특정 날짜만 스캔 및 JSON 저장 (예: 251106)")
    parser.add_argument("--quiet", action="store_true", help="간단한 출력만 표시")
    parser.add_argument("--analyze-distribution", action="store_true", help="Asset 배포 현황 분석 및 JSON 저장")
    parser.add_argument("--all", action="store_true", help="모든 JSON 파일 강제 재생성 (기존 JSON 덮어쓰기)")
    parser.add_argument("--no-lowercase", action="store_true", help="확장자 소문자 변환 스킵")

    args = parser.parse_args()

    print("="*80)
    print("FTP Asset Scanner - v1.0")
    print("="*80)

    # 0. 확장자 소문자 변환 (JSON 스캔 전 실행)
    FTP_ROOT = "/show/TPM2/management/data/ftp/X/p46_tpmovie"

    if not args.no_lowercase and not args.analyze_distribution:
        print("\n" + "="*80)
        print("🔧 확장자 소문자 변환 (JPG → jpg)")
        print("="*80)

        if args.date:
            # 특정 날짜만 변환
            target_path = os.path.join(FTP_ROOT, args.date)
            if os.path.isdir(target_path):
                print(f"대상: {args.date}")
                run_lowercase_conversion(target_path, quiet=args.quiet)
            else:
                print(f"⚠ 날짜 폴더가 없습니다: {args.date}")
        elif args.all:
            # 전체 날짜 폴더 변환
            print("대상: 전체 날짜 폴더 (--all)")
            date_folders = sorted([
                d for d in os.listdir(FTP_ROOT)
                if os.path.isdir(os.path.join(FTP_ROOT, d)) and d.isdigit() and len(d) == 6
            ])

            for date_folder in date_folders:
                target_path = os.path.join(FTP_ROOT, date_folder)
                if not args.quiet:
                    print(f"  - {date_folder}...", end=" ")
                success = run_lowercase_conversion(target_path, quiet=True)
                if not args.quiet:
                    print("✓" if success else "⚠")

            print(f"✓ 전체 {len(date_folders)}개 폴더 변환 완료")
        else:
            # 기본: 새 폴더만 (JSON이 없는 폴더)
            print("대상: 새 폴더만 (JSON 미생성)")
            date_folders = sorted([
                d for d in os.listdir(FTP_ROOT)
                if os.path.isdir(os.path.join(FTP_ROOT, d)) and d.isdigit() and len(d) == 6
            ])

            converted_count = 0
            for date_folder in date_folders:
                target_path = os.path.join(FTP_ROOT, date_folder)
                json_path = os.path.join(target_path, ".asset_index.json")

                # JSON이 없는 폴더만 변환
                if not os.path.exists(json_path):
                    if not args.quiet:
                        print(f"  - {date_folder} (신규)...", end=" ")
                    success = run_lowercase_conversion(target_path, quiet=True)
                    if not args.quiet:
                        print("✓" if success else "⚠")
                    converted_count += 1

            if converted_count == 0:
                print("  새 폴더 없음 - 스킵")
            else:
                print(f"✓ {converted_count}개 신규 폴더 변환 완료")

    scanner = FTPAssetScanner()

    # Asset 배포 현황 분석
    if args.analyze_distribution:
        print("\n✓ Asset 배포 현황 분석 모드")
        scanner.print_asset_distribution()
        output_path = scanner.export_distribution_json()
        if output_path:
            print(f"\n✓ 분석 완료: {output_path}")
        return

    # 특정 날짜만 스캔
    if args.date:
        print(f"\n✓ 특정 날짜 스캔 모드: {args.date}")
        assets = scanner.scan_all_assets()

        # 해당 날짜의 Asset과 공용 폴더 필터링
        date_assets = [a for a in assets if a.date == args.date]
        date_common_folders = [cf for cf in scanner.common_folders if cf.date == args.date]

        if not date_assets and not date_common_folders:
            print(f"⚠ {args.date} 날짜에 Asset이나 공용 폴더가 없습니다.")
            return

        print(f"✓ {args.date} 날짜에서 {len(date_assets)}개 Asset, {len(date_common_folders)}개 공용 폴더 발견")

        # JSON 저장 (--all 플래그 적용)
        json_path = scanner.save_date_json(args.date, skip_existing=not args.all)

        # JSON 저장 실패 시 exit code 1
        if not json_path:
            import sys
            sys.exit(1)

        if not args.quiet:
            # 해당 날짜 데이터만 출력
            data = scanner.get_simple_data()
            if args.date in data:
                print(f"\n[날짜폴더: {args.date}]")
                for asset_name, asset_data in sorted(data[args.date].items()):
                    print(f"  ├─ {asset_name} ({asset_data['asset_type']})")
                    print(f"  │   경로: {asset_data['path']}")
                    print(f"  │   파일 개수: {len(asset_data['files'])}개")
        return

    # 전체 스캔
    assets = scanner.scan_all_assets()

    if not args.quiet:
        # 간단한 형식으로 출력
        scanner.print_simple_data()

    print("\n" + "="*80)
    print(f"✓ 검색 완료: 총 {len(assets)}개 Asset 발견")
    print("="*80)

    # JSON 저장 (기본 동작)
    # 1. 날짜별 .asset_index.json 생성 (--all 없으면 기존 JSON 스킵)
    scanner.save_all_date_jsons(skip_existing=not args.all)

    # 2. 전체 배포 현황 .asset_distribution.json 생성
    print("\n" + "="*80)
    print("Asset 배포 현황 JSON 생성 중...")
    print("="*80)
    distribution_path = scanner.export_distribution_json()
    if distribution_path:
        print(f"✓ 배포 현황 JSON 저장 완료: {distribution_path}")

    # 3. 비정상 구조 .invalid_structure.json 생성
    if scanner.invalid_items:
        print("\n" + "="*80)
        print("비정상 폴더 구조 JSON 생성 중...")
        print("="*80)
        scanner.print_invalid_structure_summary()
        invalid_path = scanner.save_invalid_structure_json()
        if invalid_path:
            print(f"✓ 비정상 구조 JSON 저장 완료: {invalid_path}")


if __name__ == "__main__":
    main()
