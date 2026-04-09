# -*- coding: utf-8 -*-
"""
Filter 버튼들과 카운터를 묶는 컨트롤러
각 탭마다 독립적인 필터 매핑과 상태 라벨을 관리한다.
"""

from typing import List

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QLineEdit

from src.models.task_repository import TaskRepository


class FilterButtonController:
    """필터 버튼 클릭과 라벨 갱신을 담당하는 컨트롤러"""

    def __init__(self, window, tree_controllers, history_managers=None, task_repository: TaskRepository = None):
        self.window = window
        self.tree_controllers = tree_controllers
        self.history_managers = history_managers or []
        self.task_repository = task_repository
        self.current_filter = "all"  # 현재 필터 상태 저장

    def setup(self):
        filter_mapping = {
            "filterAll": "all",
            "filterPending": "pending",  # 대기: RIG final 필터
            # 아래 필터 버튼들은 임시로 비활성화 (개발 중)
            # "filterProcessing": "processing",
            # "filterCompleted": "completed",
            # "filterFailed": "failed",
            # "filterHistory": "history",
        }

        # Tab 1만 활성화 (Tab 2, 3은 개발 중)
        for tab_idx in range(1, 2):  # 1~1 (Tab 1만)
            for button_base, filter_type in filter_mapping.items():
                button_name = f"{button_base}_{tab_idx}"
                button = self.window.findChild(QPushButton, button_name)
                if button:
                    button.clicked.connect(lambda checked, ft=filter_type: self.apply_filter(ft))
                    print(f"✓ Connected {button_name} to {filter_type} filter")
                else:
                    print(f"⚠ Button not found: {button_name}")

        self.update_button_counts()

    def apply_filter(self, filter_type: str):
        self.current_filter = filter_type  # 현재 필터 상태 저장
        if filter_type == "history" and self.history_managers:
            print("\n[History Filter] Loading from JSON files...")
            for controller, history_mgr in zip(self.tree_controllers, self.history_managers):
                history_jobs = history_mgr.get_all_history(months=12)
                history_data = history_mgr.convert_history_to_tree_data(history_jobs)
                controller.populate(history_data, is_history=True)

                tab_names = ["Tractor", "Folder Copy", "Server Copy"]
                tab_name = tab_names[controller.tab_index] if controller.tab_index < len(tab_names) else f"Tab{controller.tab_index + 1}"
                print(f"  ✓ {tab_name}: {len(history_data)} history items")
        else:
            for controller in self.tree_controllers:
                controller.apply_filter(filter_type)

        self.update_button_counts()
        self.update_file_list_labels()
        self.update_file_counter_labels()

    def update_button_counts(self):
        filter_types = ["all", "pending", "processing", "completed", "failed", "history"]

        for tab_idx in range(1, 4):
            for filter_type in filter_types:
                button_base_name = f"filter{filter_type.capitalize()}"
                button_name = f"{button_base_name}_{tab_idx}"
                button = self.window.findChild(QPushButton, button_name)
                if not button:
                    continue

                controller_index = tab_idx - 1
                if filter_type == "history" and self.history_managers:
                    if controller_index < len(self.history_managers):
                        history_mgr = self.history_managers[controller_index]
                        history_jobs = history_mgr.get_all_history(months=12)
                        count = len(history_jobs)
                    else:
                        count = 0
                else:
                    if self.task_repository:
                        count = len(self.task_repository.get_filtered_tasks(controller_index, filter_type))
                    else:
                        count = 0

                current_text = button.text()
                icon_part = "".join(filter(lambda ch: not ch.isdigit() and ch != " ", current_text)).strip()
                if not icon_part:
                    icon_map = {
                        "all": "☰ 전체",
                        "pending": "⏱ 대기",
                        "processing": "⟳ 처리중",
                        "completed": "✓ 완료",
                        "failed": "✗ 실패",
                        "history": "📋 History",
                    }
                    icon_part = icon_map.get(filter_type, filter_type.capitalize())

                button.setText(f"{icon_part} {count}")

    def update_file_list_labels(self):
        for idx, controller in enumerate(self.tree_controllers):
            label_name = f"fileListLabel_{idx + 1}"
            label = self.window.findChild(QLabel, label_name)
            if not label:
                continue

            if controller.tree and not controller.tree.isHidden():
                item_count = controller.tree.topLevelItemCount()
            elif controller.history_table and not controller.history_table.isHidden():
                item_count = controller.history_model.rowCount() if controller.history_model else 0
            else:
                item_count = 0

            label.setText(f"파일 목록 ({item_count})")
            print(f"✓ Updated file list label for tab {idx + 1}: {item_count} items")

    def update_file_counter_labels(self):
        for idx, controller in enumerate(self.tree_controllers):
            counter_name = f"fileCounter_{idx + 1}"
            counter = self.window.findChild(QLabel, counter_name)
            if not counter or not controller.tree:
                continue

            checked_count = 0
            for i in range(controller.tree.topLevelItemCount()):
                item = controller.tree.topLevelItem(i)
                if item and item.checkState(0) == Qt.Checked:
                    checked_count += 1

            counter.setText(f"파일 목록 {checked_count}개 선택")
            print(f"✓ Updated file counter for tab {idx + 1}: {checked_count} selected items")

    def setup_search(self):
        """검색 라인에디터 설정"""
        for tab_idx in range(1, 4):  # Tab 1, 2, 3
            search_name = f"searchLineEdit_{tab_idx}"
            search_edit = self.window.findChild(QLineEdit, search_name)
            if search_edit:
                controller_index = tab_idx - 1
                search_edit.textChanged.connect(
                    lambda text, idx=controller_index: self.filter_by_search(text, idx)
                )
                print(f"✓ Connected {search_name} to search filter")
            else:
                print(f"⚠ SearchLineEdit not found: {search_name}")

    def filter_by_search(self, search_text: str, controller_index: int):
        """검색어로 트리 아이템 필터링

        Args:
            search_text: 검색어
            controller_index: 컨트롤러 인덱스 (0, 1, 2)
        """
        if controller_index >= len(self.tree_controllers):
            return

        controller = self.tree_controllers[controller_index]
        if not controller.tree:
            return

        search_lower = search_text.lower().strip()
        visible_count = 0

        for i in range(controller.tree.topLevelItemCount()):
            item = controller.tree.topLevelItem(i)
            if not item:
                continue

            # ASSET NAME 컬럼 (1번)과 FTP Asset 컬럼 (2번) 검색
            asset_name = item.text(1).lower()
            ftp_asset = item.text(2).lower()

            # 검색어가 비어있으면 모두 표시, 아니면 매칭되는 것만 표시
            if not search_lower or search_lower in asset_name or search_lower in ftp_asset:
                item.setHidden(False)
                visible_count += 1
            else:
                item.setHidden(True)

        # 파일 목록 라벨 업데이트
        label_name = f"fileListLabel_{controller_index + 1}"
        label = self.window.findChild(QLabel, label_name)
        if label:
            label.setText(f"파일 목록 ({visible_count})")
