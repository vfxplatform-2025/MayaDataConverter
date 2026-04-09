# -*- coding: utf-8 -*-
"""
히스토리 JSON 저장/조회 책임 모델
각 탭별로 월별 JSON을 만들고, 오래된 데이터를 정리하는 책임을 분리
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional


class HistoryManager:
    """히스토리 데이터 저장 및 렌더링용 변환을 제공하는 모델"""

    TAB_NAMES = {
        0: "tractor",
        1: "folder_copy",
        2: "server_copy",
    }

    def __init__(self, tab_index: int):
        self.tab_index = tab_index
        self.tab_name = self.TAB_NAMES.get(tab_index, "unknown")
        self.history_dir = Path.home() / ".mayaDataConverter" / "history"
        self.config_dir = Path.home() / ".mayaDataConverter"
        self._ensure_directories()

    def _ensure_directories(self):
        self.history_dir.mkdir(parents=True, exist_ok=True)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        print(f"✓ History directory: {self.history_dir}")

    def _get_month_file(self, date: Optional[datetime] = None) -> Path:
        if date is None:
            date = datetime.now()
        month_str = date.strftime("%Y-%m")
        return self.history_dir / f"{self.tab_name}_{month_str}.json"

    def _read_month_file(self, file_path: Path):
        if not file_path.exists():
            return {"month": file_path.stem, "jobs": []}

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as exc:
            print(f"⚠ Failed to read {file_path}: {exc}")
            return {"month": file_path.stem, "jobs": []}

    def _write_month_file(self, file_path: Path, data: dict):
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"✓ Saved history to {file_path}")
        except Exception as exc:
            print(f"⚠ Failed to write {file_path}: {exc}")

    def add_job(
        self,
        asset: str,
        scene_path: str,
        status: str,
        job_id: str,
        user: str = "unknown",
        maya_version: str = "Maya 2024",
        textures: int = 0,
        note: str = "",
    ):
        now = datetime.now()
        month_file = self._get_month_file(now)
        history_data = self._read_month_file(month_file)

        job_record = {
            "id": len(history_data["jobs"]) + 1,
            "date": now.strftime("%Y-%m-%d"),
            "startTime": now.strftime("%H:%M:%S"),
            "endTime": now.strftime("%H:%M:%S"),
            "asset": asset,
            "scenePath": scene_path,
            "status": status,
            "jobId": job_id,
            "user": user,
            "mayaVersion": maya_version,
            "textures": textures,
            "note": note,
        }

        history_data["jobs"].append(job_record)
        self._write_month_file(month_file, history_data)
        print(f"✓ Added job to history: {asset} ({job_id})")

    def get_all_history(self, months: int = 12):
        all_jobs = []
        now = datetime.now()

        for i in range(months):
            target_date = now - timedelta(days=i * 30)
            month_file = self._get_month_file(target_date)

            if month_file.exists():
                history_data = self._read_month_file(month_file)
                all_jobs.extend(history_data.get("jobs", []))

        print(f"✓ Loaded {len(all_jobs)} jobs from history")
        return all_jobs

    def cleanup_old_history(self, keep_months: int = 12):
        if not self.history_dir.exists():
            return

        cutoff_date = datetime.now() - timedelta(days=keep_months * 30)
        pattern = f"{self.tab_name}_*.json"

        for file_path in self.history_dir.glob(pattern):
            try:
                date_part = file_path.stem.replace(f"{self.tab_name}_", "")
                file_date = datetime.strptime(date_part, "%Y-%m")
                if file_date < cutoff_date:
                    file_path.unlink()
                    print(f"✓ Deleted old history: {file_path.name}")
            except Exception as exc:
                print(f"⚠ Failed to cleanup {file_path.name}: {exc}")

    def convert_history_to_tree_data(self, history_jobs: List[dict]):
        tree_data = []

        for job in history_jobs:
            asset = job.get("asset", "")
            scene_path = job.get("scenePath", "")
            status = job.get("status", "")
            last_convert = job.get("date", "")
            mtime = job.get("date", "")
            latest = False
            job_id = job.get("jobId", "")

            tree_data.append((asset, scene_path, status, last_convert, mtime, latest, job_id))

        return tree_data
