# -*- coding: utf-8 -*-
"""
동적 작업 데이터를 관리하는 저장소
필터링/상태 변경/히스토리 기록에 필요한 정보를 제공하여 Controller와 HistoryManager를 연결
"""

from dataclasses import dataclass, field
from typing import Dict, List

from src.models.history_manager import HistoryManager
from src.models.tab_data_manager import TabDataManager


@dataclass
class TaskRecord:
    """
    작업 레코드 데이터 클래스

    데이터 구조:
        (asset_code, asset_name, ftp_asset_path, ftp_date, status,
         last_convert, mtime, latest, job_id, asset_type,
         vtool_status_list, vtool_ftp_latest_date, current_working_date,
         current_working_proxy_date, current_location, proxy_mtime, master_mtime,
         recent_history, scene_description, asset_id, rig_status, lookdev_status)
    """
    asset_code: str
    asset: str
    ftp_asset_path: str
    ftp_date: str
    status: str
    last_convert: str
    mtime: str
    latest: bool
    job_id: str
    asset_type: str
    vtool_status_list: str
    vtool_ftp_latest_date: str
    vtool_current_working_date: str
    vtool_current_working_proxy_date: str
    vtool_current_location: str
    proxy_mtime: str
    master_mtime: str
    recent_history: str
    scene_description: str = ""
    asset_id: int = None  # ShotGrid Asset ID
    rig_status: str = "-"  # Rig task status
    lookdev_status: str = "-"  # Lookdev task status
    history_logged: bool = field(default=False)

    def as_tuple(self):
        """TreeView에서 사용할 튜플 형식으로 반환"""
        return (
            self.asset_code,
            self.asset,
            self.ftp_asset_path,
            self.ftp_date,
            self.status,
            self.last_convert,
            self.mtime,
            self.latest,
            self.job_id,
            self.asset_type,
            self.vtool_status_list,
            self.vtool_ftp_latest_date,
            self.vtool_current_working_date,
            self.vtool_current_working_proxy_date,
            self.vtool_current_location,
            self.proxy_mtime,
            self.master_mtime,
            self.recent_history,
            self.scene_description,
            self.asset_id,
            self.rig_status,
            self.lookdev_status,
        )


class TaskRepository:
    """탭 단위 작업 목록을 조건에 따라 반환하고 히스토리 기록을 트리거한다."""

    def __init__(self, history_managers: List[HistoryManager]):
        self.history_managers = history_managers
        self._tab_tasks: Dict[int, List[TaskRecord]] = {
            i: [TaskRecord(*self._normalize_row(row)) for row in TabDataManager.get_tab_data(i)]
            for i in range(3)
        }

    @staticmethod
    def _normalize_row(row):
        defaults = [
            "-", "-", "-", "-", "-", "-", "-", False, "-", "-",
            "-", "-", "-", "-", "-", "-", "-", "-", "",
            None, "-", "-",  # asset_id, rig_status, lookdev_status
        ]
        normalized = list(row)
        for i in range(len(defaults)):
            if i >= len(normalized):
                normalized.append(defaults[i])
        return tuple(normalized[:22])

    def get_tab_data(self, tab_index: int) -> List[tuple]:
        return [record.as_tuple() for record in self._tab_tasks.get(tab_index, [])]

    def get_filtered_tasks(self, tab_index: int, filter_type: str) -> List[tuple]:
        records = self._tab_tasks.get(tab_index, [])
        if filter_type == "all":
            return [record.as_tuple() for record in records]

        filters = {
            "pending": lambda r: r.rig_status == "final",  # 대기: RIG가 final인 에셋
            "processing": lambda r: r.status == "RUNNING",
            "completed": lambda r: r.status == "DONE",
            "failed": lambda r: r.status == "FAILED",
        }

        matcher = filters.get(filter_type)
        return [record.as_tuple() for record in records if matcher and matcher(record)]

    def refresh(self):
        """ShotGrid에서 데이터를 다시 로드하여 캐시 갱신"""
        self._tab_tasks = {
            i: [TaskRecord(*self._normalize_row(row)) for row in TabDataManager.get_tab_data(i)]
            for i in range(3)
        }

    def sync_history(self):
        """DONE/FAILED 상태를 히스토리에 기록하고 중복 방지"""
        for tab_index, history_mgr in enumerate(self.history_managers):
            for record in self._tab_tasks.get(tab_index, []):
                if record.status in ("DONE", "FAILED") and not record.history_logged:
                    history_mgr.add_job(
                        record.asset,
                        record.asset,  # path 필드 제거됨, asset 이름 사용
                        record.status,
                        record.job_id or "AUTO",
                        user="system",
                        maya_version="Maya 2024",
                        textures=0,
                        note="Automatic sync from task repository",
                    )
                    record.history_logged = True
