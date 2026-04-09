#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
탭별 데이터 저장 및 필터링을 책임지는 모델
RunApp 내부의 정적 샘플 데이터를 분리하여 MVC Model 계층으로 조직함
"""

import re
import sys
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict
from src.services.service_initializer import get_service_initializer


class TabDataManager:
    """각 탭의 정적 작업 데이터를 관리하는 모델"""

    # FTP 에셋 캐시 (한 번만 로드)
    # 구조: {asset_name: (path, date)}
    _ftp_assets_cache: Dict[str, Tuple[str, str]] = None

    @classmethod
    def get_ftp_assets(cls) -> Dict[str, Tuple[str, str]]:
        """FTP 에셋 distribution 파일 로드 및 캐싱 (에셋 이름 -> (경로, 최신날짜) 매핑)"""
        if cls._ftp_assets_cache is None:
            cls._ftp_assets_cache = {}
            try:
                distribution_file = Path("/show/TPM2/management/data/ftp/X/p46_tpmovie/.asset_distribution.json")

                with open(distribution_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # assets 배열 처리
                for asset_info in data.get('assets', []):
                    asset_name = asset_info.get('asset_name')
                    distributions = asset_info.get('distributions', [])

                    if asset_name and distributions:
                        # 최신 날짜 추출 (distributions 배열에서 날짜 max)
                        latest_date = max(d['date'] for d in distributions)

                        # path는 asset_name으로 설정 (표시용)
                        asset_path = asset_name

                        cls._ftp_assets_cache[asset_name] = (asset_path, latest_date)

                print(f"✓ FTP 에셋 {len(cls._ftp_assets_cache)}개 로드 (.asset_distribution.json 기반, 최신 날짜 추출)")
            except Exception as e:
                print(f"⚠ FTP 에셋 로드 실패: {e}")
                import traceback
                traceback.print_exc()

        return cls._ftp_assets_cache

    @staticmethod
    def extract_bracket_name(description: str) -> str:
        """
        Description에서 [브라켓] 안의 이름을 추출

        Args:
            description: ShotGrid Asset description

        Returns:
            브라켓 안의 이름, 없으면 빈 문자열
        """
        if not description:
            return ""

        pattern = r'\[([^\]]+)\]'
        matches = re.findall(pattern, description)
        return matches[0] if matches else ""

    # 데이터 구조: (에셋코드, 실제이름, X_proxy이름, 날짜, 상태, 마지막변환, 수정시간, Latest, JobID, 타입)
    TAB1_TRACTOR_DATA: List[Tuple[str, str, str, str, str, str, str, bool, str, str]] = [
        ("A001_lgt", "A001_lgt.ma", "-", "-", "RUNNING", "2025-11-10", "2025-11-09", True, "123456", "cha"),
        ("A002_anim", "A002_anim.ma", "-", "-", "DONE", "2025-11-11", "2025-11-10", True, "123392", "cha"),
        ("A003_fx", "A003_fx.ma", "-", "-", "FAILED", "2025-11-12", "2025-11-11", False, "123120", "fx"),
        ("A004_sim", "A004_sim.ma", "-", "-", "QUEUED", "2025-11-13", "2025-11-12", True, "-", "fx"),
        ("A005_mdl", "A005_mdl.ma", "-", "-", "RUNNING", "2025-11-14", "2025-11-13", False, "123789", "prop"),
        ("A006_lgt", "A006_lgt.ma", "-", "-", "DONE", "2025-11-10", "2025-11-09", True, "123991", "cha"),
        ("A007_comp", "A007_comp.ma", "-", "-", "QUEUED", "2025-11-15", "2025-11-14", False, "-", "comp"),
        ("A008_lgt", "A008_lgt.ma", "-", "-", "FAILED", "2025-11-16", "2025-11-15", False, "123999", "cha"),
        ("A009_comp", "A009_comp.ma", "-", "-", "DONE", "2025-11-15", "2025-11-14", True, "123888", "comp"),
        ("A010_fx", "A010_fx.ma", "-", "-", "DONE", "2025-11-16", "2025-11-15", True, "123777", "fx"),
    ]

    # 데이터 구조: (에셋코드, 실제이름, X_proxy이름, 날짜, 상태, 마지막변환, 수정시간, Latest, JobID, 타입)
    TAB2_FOLDER_COPY_DATA: List[Tuple[str, str, str, str, str, str, str, bool, str, str]] = [
        ("B001_assets", "B001_assets.zip", "-", "-", "RUNNING", "2025-11-15", "2025-11-14", True, "CP001", "file"),
        ("B002_textures", "B002_textures.zip", "-", "-", "DONE", "2025-11-14", "2025-11-13", True, "CP002", "file"),
        ("B003_models", "B003_models.zip", "-", "-", "RUNNING", "2025-11-16", "2025-11-15", True, "CP003", "file"),
        ("B004_scenes", "B004_scenes.zip", "-", "-", "DONE", "2025-11-13", "2025-11-12", True, "CP004", "file"),
        ("B005_cache", "B005_cache.zip", "-", "-", "RUNNING", "2025-11-17", "2025-11-16", False, "CP005", "file"),
        ("B006_renders", "B006_renders.zip", "-", "-", "DONE", "2025-11-12", "2025-11-11", True, "CP006", "file"),
        ("B007_comp", "B007_comp.zip", "-", "-", "DONE", "2025-11-11", "2025-11-10", True, "CP007", "file"),
    ]

    # 데이터 구조: (에셋코드, 실제이름, X_proxy이름, 날짜, 상태, 마지막변환, 수정시간, Latest, JobID, 타입)
    TAB3_SERVER_COPY_DATA: List[Tuple[str, str, str, str, str, str, str, bool, str, str]] = [
        ("C001_project", "C001_project.tar", "-", "-", "RUNNING", "2025-11-16", "2025-11-15", True, "SRV001", "file"),
        ("C002_shaders", "C002_shaders.tar", "-", "-", "DONE", "2025-11-15", "2025-11-14", True, "SRV002", "file"),
        ("C003_textures", "C003_textures.tar", "-", "-", "DONE", "2025-11-14", "2025-11-13", True, "SRV003", "file"),
        ("C004_cache", "C004_cache.tar", "-", "-", "RUNNING", "2025-11-17", "2025-11-16", False, "SRV004", "file"),
        ("C005_assets", "C005_assets.tar", "-", "-", "FAILED", "2025-11-18", "2025-11-17", False, "SRV005", "file"),
    ]

    @classmethod
    def load_shotgrid_assets(cls) -> List[Tuple[str, str, str, str, str, str, str, bool, str, str]]:
        """
        ShotGrid에서 TPM2 프로젝트의 Asset 정보를 로드하여
        TAB1 형식의 데이터로 변환

        Returns:
            List[Tuple]: (asset_code, real_name, x_proxy, date, status, last_convert, scene_mtime, latest, job_id, asset_type)
        """
        print("  📡 load_shotgrid_assets() 호출됨 - ShotGrid에서 데이터 로드 중...")
        try:
            service_init = get_service_initializer()

            if not service_init.is_shotgun_available():
                print("⚠ Shotgun not available, using sample data")
                return cls.TAB1_TRACTOR_DATA

            shotgun_service = service_init.get_shotgun_service()
            project = service_init.get_current_project()

            # FTP 에셋 로드 (구조: {asset_name: (path, date)})
            ftp_assets = cls.get_ftp_assets()

            # Rig task status 로드 (구조: {asset_id: status})
            rig_statuses = shotgun_service.get_rig_task_statuses(project=project)
            print(f"✓ Rig task status {len(rig_statuses)}개 로드")

            # Lookdev task status 로드 (구조: {asset_id: status})
            lookdev_statuses = shotgun_service.get_lookdev_task_statuses(project=project)
            print(f"✓ Lookdev task status {len(lookdev_statuses)}개 로드")

            # ShotGrid에서 Asset 리스트 조회 (모든 vtool 커스텀 필드 포함)
            assets = shotgun_service.list_assets(
                project=project,
                fields=[
                    'code',
                    'sg_asset_scene_description',
                    'sg_asset_type',
                    'sg_vtool_status_list',
                    'sg_vtool_ftp_latest_date',
                    'sg_vtool_current_working_date',
                    'sg_vtool_current_working_proxy_date',
                    'sg_vtool_current_location',
                    'sg_vtool_proxy_mtime',
                    'sg_vtool_master_mtime',
                    'sg_vtool_recent_history',
                ],
                limit=0
            )
            # print(f"\n{'=' * 80}")
            # print(f"✓ ShotGrid에서 총 {len(assets)}개의 에셋을 로드했습니다")
            # print(f"{'=' * 80}\n")

            # 디버그: 모든 asset의 sg_vtool_current_working_proxy_date 필드 데이터 출력 (주석 처리)
            # print("\n" + "=" * 100)
            # print("🔍 sg_vtool_current_working_proxy_date 필드 전체 데이터 (총 {}개 에셋)".format(len(assets)))
            # print("=" * 100)

            # 데이터가 있는 에셋과 없는 에셋 통계 (주석 처리)
            # has_proxy_date = 0
            # no_proxy_date = 0
            #
            # for i, asset in enumerate(assets, 1):
            #     asset_code = asset.get('code', 'Unknown')
            #     proxy_date = asset.get('sg_vtool_current_working_proxy_date')
            #
            #     if proxy_date:
            #         has_proxy_date += 1
            #         status_marker = "✓"
            #     else:
            #         no_proxy_date += 1
            #         status_marker = "✗"
            #         proxy_date = "None"
            #
            #     print(f"{i:3d}. [{status_marker}] {asset_code:30} | sg_vtool_current_working_proxy_date: {proxy_date}")
            #
            # print("=" * 100)
            # print(f"📊 통계:")
            # print(f"   - 데이터 있음: {has_proxy_date}개")
            # print(f"   - 데이터 없음: {no_proxy_date}개")
            # print(f"   - 전체: {len(assets)}개")
            # print("=" * 100 + "\n")

            # ShotGrid Asset을 TAB1 데이터 형식으로 변환
            converted_data = []
            matched_count = 0

            # 디버그: 모든 에셋의 sg_asset_scene_description 출력 (주석 처리)
            # print("\n=== 전체 ShotGrid 에셋 sg_asset_scene_description 리스트 ===")
            # print(f"총 {len(assets)}개 에셋\n")
            # for i, asset in enumerate(assets):
            #     scene_desc = asset.get('sg_asset_scene_description', '')
            #     asset_type = asset.get('sg_asset_type', '-')
            #     if scene_desc:
            #         print(f"  {i+1:3d}. {asset.get('code'):20s} | SceneDesc: {scene_desc:50s} | Type: {asset_type}")
            #     else:
            #         print(f"  {i+1:3d}. {asset.get('code'):20s} | SceneDesc: (비어있음) | Type: {asset_type}")
            # print()

            # 디버그: FTP 에셋 딕셔너리의 키 몇 개 출력 (주석 처리)
            # print("\n=== FTP 에셋 딕셔너리 샘플 (처음 10개) ===")
            # for i, key in enumerate(list(ftp_assets.keys())[:10]):
            #     print(f"  FTP Key {i+1}: '{key}'")
            # print()

            # 상태 통계
            status_stats = {"None": 0, "wait": 0, "new": 0}

            for asset in assets:
                asset_code = asset.get('code', 'Unknown')
                asset_type = asset.get('sg_asset_type', '-')
                scene_description = asset.get('sg_asset_scene_description', '')

                # sg_asset_scene_description을 확장자 없이 실제 에셋 이름으로 사용
                real_asset_name = Path(scene_description).stem if scene_description else "-"

                # FTP 에셋과 매칭 (scene_description 기반 직접 매칭)
                if scene_description and scene_description in ftp_assets:
                    matched_count += 1

                # FTP Asset 경로/날짜 조회 (scene_description 우선, 없으면 asset_code)
                ftp_key = scene_description if scene_description else asset_code
                ftp_entry = ftp_assets.get(ftp_key, ("-", "-"))
                ftp_path = ftp_entry[0]
                ftp_date = ftp_entry[1]

                # 상태 결정: date 데이터를 최우선으로 체크
                if ftp_date and ftp_date not in ("-", "", None):
                    # ★ KEY LOGIC: date 데이터가 있으면 무조건 new (scene_description 유무와 무관)
                    status = "new"
                elif not scene_description:
                    # scene_description도 없고 date도 없으면 None
                    status = "None"
                elif scene_description in ftp_assets:
                    # FTP Asset에 매칭되면 new
                    status = "new"
                elif ftp_path == "-" or ftp_date == "-":
                    # FTP 데이터가 완전히 없으면 None
                    status = "None"
                else:
                    # scene_description은 있지만 FTP Asset에도 없고 date도 없으면 wait
                    status = "wait"

                # 상태 통계 업데이트
                status_stats[status] += 1

                # FTP Asset 컬럼 표시: date가 있으면 scene_description 표시, 없으면 "-"
                ftp_asset_display = scene_description if (scene_description and ftp_date not in ("-", "", None)) else "-"

                # 데이터 구조: (에셋코드, 표시명, FTP Asset 경로, FTP 날짜, 상태, 마지막 컨버트, 씬 수정시간,
                #  Latest 플래그, Tractor Job ID, Asset 타입,
                #  ShotGrid 커스텀 필드들: status_list, ftp_latest_date, current_working_date,
                #  current_working_proxy_date, current_location, proxy_mtime, master_mtime, recent_history,
                #  scene_description, asset_id, rig_status, lookdev_status)
                asset_id = asset.get('id')
                rig_status = rig_statuses.get(asset_id, "-")  # Rig task status
                lookdev_status = lookdev_statuses.get(asset_id, "-")  # Lookdev task status
                converted_data.append((
                    asset_code,                                                      # 에셋 코드
                    real_asset_name,                                                 # 표시명 (scene_description)
                    ftp_asset_display,                                               # FTP Asset 경로
                    ftp_date,                                                        # FTP 날짜
                    status,                                                          # 상태 (new/wait/None)
                    "-",                                                             # 마지막 컨버트 (TODO)
                    "-",                                                             # 씬 수정시간 (TODO)
                    False,                                                           # Latest 플래그 (TODO)
                    asset.get('sg_tractor_job_id', "-"),                            # Tractor Job ID
                    asset_type,                                                      # Asset 타입
                    asset.get('sg_vtool_status_list', "-"),                         # VTool 상태
                    asset.get('sg_vtool_ftp_latest_date', "-"),                     # FTP 최신 날짜
                    asset.get('sg_vtool_current_working_date', "-"),                # 현재 작업 날짜
                    asset.get('sg_vtool_current_working_proxy_date', "-"),          # 현재 작업 Proxy 날짜
                    asset.get('sg_vtool_current_location', "-"),                    # 현재 위치
                    asset.get('sg_vtool_proxy_mtime', "-"),                         # X_proxy 수정 시간
                    asset.get('sg_vtool_master_mtime', "-"),                        # X_master 수정 시간
                    asset.get('sg_vtool_recent_history', "-"),                      # 최근 이력
                    scene_description,                                               # scene_description (원본)
                    asset_id,                                                        # ShotGrid Asset ID
                    rig_status,                                                      # Rig task status
                    lookdev_status,                                                  # Lookdev task status
                ))

            # print(f"✓ FTP 매칭: {matched_count}/{len(assets)} 에셋")
            # print(f"\n=== 상태별 통계 ===")
            # print(f"  None (scene_description 없음): {status_stats['None']}개")
            # print(f"  wait (FTP 매칭 안됨):         {status_stats['wait']}개")
            # print(f"  new  (FTP 매칭됨):            {status_stats['new']}개")
            # print()
            return converted_data

        except Exception as e:
            print(f"✗ Failed to load ShotGrid assets: {e}")
            import traceback
            traceback.print_exc()
            return cls.TAB1_TRACTOR_DATA

    @classmethod
    def get_tab_data(cls, tab_index: int):
        """인덱스에 해당하는 탭 데이터를 반환"""
        # TAB1은 ShotGrid에서 동적으로 로드
        if tab_index == 0:
            return cls.load_shotgrid_assets()

        mapping = {
            1: cls.TAB2_FOLDER_COPY_DATA,
            2: cls.TAB3_SERVER_COPY_DATA,
        }
        return mapping.get(tab_index, [])

    @classmethod
    def get_filtered_data(cls, tab_index: int, filter_type: str):
        """필터 타입에 따라 데이터를 선별하여 반환"""
        data = cls.get_tab_data(tab_index)

        filters = {
            "pending": lambda d: d[4] == "QUEUED",
            "processing": lambda d: d[4] == "RUNNING",
            "completed": lambda d: d[4] == "DONE",
            "failed": lambda d: d[4] == "FAILED",
            "history": lambda d: d[4] in ["DONE", "FAILED"],
        }

        if filter_type == "all":
            return data

        matcher = filters.get(filter_type)
        return [d for d in data if matcher(d)] if matcher else []

    @classmethod
    def sync_ftp_dates_to_shotgrid(cls, project_id: int = 176) -> Dict[str, any]:
        """
        FTP 최신 날짜를 ShotGrid의 sg_vtool_ftp_latest_date 필드에 동기화

        Args:
            project_id: ShotGrid 프로젝트 ID (기본값: 176 = TPM2)

        Returns:
            dict: 동기화 결과
                {
                    'success': bool,
                    'total_ftp_assets': int,
                    'matched_assets': int,
                    'updated_assets': int,
                    'skipped_assets': int,
                    'error': str (실패 시)
                }
        """
        try:
            # 1. FTP assets 로드
            ftp_assets = cls.get_ftp_assets()
            print(f"✓ FTP 에셋 {len(ftp_assets)}개 로드 완료")

            # 2. ShotGrid 초기화 및 Assets 조회
            service_initializer = get_service_initializer()
            shotgun_service = service_initializer.get_shotgun_service()

            project = {"type": "Project", "id": project_id}
            sg_assets = shotgun_service.list_assets(
                project=project,
                fields=[
                    'id',
                    'code',
                    'sg_asset_scene_description',
                    'sg_vtool_ftp_latest_date'
                ],
                limit=0  # 모든 Asset 조회
            )

            print(f"✓ ShotGrid Asset {len(sg_assets)}개 조회 완료")

            # 3. FTP asset과 매칭 및 업데이트 리스트 구성
            updates = []
            matched_count = 0
            skipped_count = 0

            for sg_asset in sg_assets:
                asset_id = sg_asset['id']
                asset_code = sg_asset.get('code', '')
                scene_description = sg_asset.get('sg_asset_scene_description', '')
                current_ftp_date = sg_asset.get('sg_vtool_ftp_latest_date', '')

                # scene_description으로 FTP asset 찾기
                if not scene_description:
                    continue

                ftp_entry = ftp_assets.get(scene_description)
                if not ftp_entry:
                    continue

                matched_count += 1
                ftp_path, ftp_date = ftp_entry

                # 날짜가 다르면 업데이트 리스트에 추가
                if ftp_date != current_ftp_date:
                    updates.append({
                        'asset_id': asset_id,
                        'ftp_date': ftp_date
                    })
                    print(f"  - {asset_code} ({scene_description}): {current_ftp_date} → {ftp_date}")
                else:
                    skipped_count += 1

            # 4. Batch 업데이트 실행
            if updates:
                print(f"\n업데이트 시작: {len(updates)}개 Asset...")
                success = shotgun_service.batch_update_ftp_latest_dates(updates)

                if success:
                    print(f"✓ ShotGrid 동기화 완료: {len(updates)}개 업데이트")
                else:
                    return {
                        'success': False,
                        'error': 'Batch 업데이트 실패'
                    }
            else:
                print("업데이트 필요한 Asset 없음 (모두 최신 상태)")

            return {
                'success': True,
                'total_ftp_assets': len(ftp_assets),
                'matched_assets': matched_count,
                'updated_assets': len(updates),
                'skipped_assets': skipped_count
            }

        except Exception as e:
            print(f"✗ FTP 날짜 동기화 실패: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e)
            }
