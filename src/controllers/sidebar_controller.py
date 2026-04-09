# -*- coding: utf-8 -*-
"""
사이드바 컨트롤러 - Quick Info 및 파일 정보 업데이트
트리 선택 시 FTP 배포 데이터 기반으로 사이드바 정보 표시
"""

from __future__ import annotations

from typing import Optional, TYPE_CHECKING

from PySide6.QtWidgets import QLabel, QWidget, QPushButton, QTreeWidget, QTreeWidgetItem, QSizePolicy

from src.services.ftp_data_service import get_ftp_data_service

if TYPE_CHECKING:
    from PySide6.QtWidgets import QMainWindow


class SidebarController:
    """사이드바 업데이트를 관리하는 컨트롤러"""

    def __init__(self, window: "QMainWindow", tab_index: int):
        """
        Args:
            window: 메인 윈도우
            tab_index: 탭 인덱스 (0, 1, 2)
        """
        self.window = window
        self.tab_index = tab_index
        self.suffix = f"_{tab_index + 1}"  # _1, _2, _3
        self.ftp_service = get_ftp_data_service()

        # Quick Info 라벨 캐싱
        self._quick_info_labels = {}
        self._file_info_labels = {}
        self._cache_labels()

    def _cache_labels(self):
        """라벨 위젯 캐싱"""
        # Quick Info 섹션 라벨
        quick_info_names = [
            "totalLabel", "totalValue",
            "completedLabel", "completedValue",
            "processingLabel", "processingValue",
            "failedLabel", "failedValue",
        ]
        for name in quick_info_names:
            widget = self.window.findChild(QLabel, f"{name}{self.suffix}")
            if widget:
                self._quick_info_labels[name] = widget

        # 파일 정보 섹션 라벨
        file_info_names = [
            "fileName", "filePath",
            "sizeLabel", "sizeValue",
            "statusText",
            "modifiedLabel", "modifiedValue",
        ]
        for name in file_info_names:
            widget = self.window.findChild(QLabel, f"{name}{self.suffix}")
            if widget:
                self._file_info_labels[name] = widget

        # statusBadge는 QPushButton임
        status_badge = self.window.findChild(QPushButton, f"statusBadge{self.suffix}")
        if status_badge:
            self._file_info_labels["statusBadge"] = status_badge

    def connect_tree(self, tree: QTreeWidget):
        """트리 위젯에 선택 이벤트 연결"""
        tree.itemClicked.connect(self._on_item_selected)
        tree.currentItemChanged.connect(self._on_current_changed)

    def _on_item_selected(self, item: QTreeWidgetItem, column: int):
        """아이템 클릭 시 사이드바 업데이트"""
        self._update_sidebar(item)

    def _on_current_changed(self, current: QTreeWidgetItem, previous: QTreeWidgetItem):
        """현재 아이템 변경 시 사이드바 업데이트"""
        if current:
            self._update_sidebar(current)

    def _update_sidebar(self, item: QTreeWidgetItem):
        """선택된 아이템 정보로 사이드바 업데이트"""
        if not item:
            return

        # 컬럼 데이터 추출
        # 0: SELECT, 1: ASSET, 2: FTP_ASSET, 3: STATUS, 4: TYPE, 5: FTP, 6: X_PROXY, 7: X_MASTER, 8: PROGRESS
        asset_name = item.text(1)  # ASSET (ShotGrid code)
        scene_description = item.text(2)  # FTP_ASSET (scene_description)
        status = item.text(3)  # STATUS
        asset_type = item.text(4)  # TYPE

        # FTP 데이터 조회
        ftp_info = self.ftp_service.get_asset_info_summary(scene_description)

        # Quick Info 업데이트
        self._update_quick_info(ftp_info, asset_type)

        # 파일 정보 업데이트
        self._update_file_info(asset_name, scene_description, status, ftp_info)

    def _update_quick_info(self, ftp_info: dict, asset_type: str):
        """Quick Info 섹션 업데이트"""
        # 라벨 텍스트 변경 (기존: Total Files → 입고 횟수 등)
        if "totalLabel" in self._quick_info_labels:
            self._quick_info_labels["totalLabel"].setText("입고 횟수:")
        if "totalValue" in self._quick_info_labels:
            count = ftp_info.get("distribution_count", 0)
            self._quick_info_labels["totalValue"].setText(f"{count}회")

        if "completedLabel" in self._quick_info_labels:
            self._quick_info_labels["completedLabel"].setText("최근 입고:")
        if "completedValue" in self._quick_info_labels:
            latest = ftp_info.get("latest_date", "-")
            self._quick_info_labels["completedValue"].setText(latest)
            # 녹색 컬러 적용
            self._quick_info_labels["completedValue"].setStyleSheet(
                "color: #10b981; font-size: 13px; font-weight: bold;"
            )

        if "processingLabel" in self._quick_info_labels:
            self._quick_info_labels["processingLabel"].setText("텍스처 수:")
        if "processingValue" in self._quick_info_labels:
            tex_count = ftp_info.get("texture_count", 0)
            self._quick_info_labels["processingValue"].setText(f"{tex_count}개")
            # 기본 컬러
            self._quick_info_labels["processingValue"].setStyleSheet(
                "color: #e2e8f0; font-size: 13px; font-weight: bold;"
            )

        if "failedLabel" in self._quick_info_labels:
            self._quick_info_labels["failedLabel"].setText("타입:")
        if "failedValue" in self._quick_info_labels:
            atype = ftp_info.get("asset_type", asset_type or "-")
            type_display = self._get_type_display(atype)
            self._quick_info_labels["failedValue"].setText(type_display)
            # 타입별 컬러
            color = self._get_type_color(atype)
            self._quick_info_labels["failedValue"].setStyleSheet(
                f"color: {color}; font-size: 13px; font-weight: bold;"
            )

    def _update_file_info(self, asset_name: str, scene_description: str, status: str, ftp_info: dict):
        """파일 정보 섹션 업데이트"""
        # 파일명 = Asset Name
        if "fileName" in self._file_info_labels:
            self._file_info_labels["fileName"].setText(asset_name or "-")

        # 파일 경로 = 입고 날짜들
        if "filePath" in self._file_info_labels:
            dates = ftp_info.get("distribution_dates", [])
            if dates:
                dates_str = ", ".join(dates)
                self._file_info_labels["filePath"].setText(f"입고: {dates_str}")
            else:
                self._file_info_labels["filePath"].setText("입고 기록 없음")

        # Size = Maya 파일 정보
        if "sizeLabel" in self._file_info_labels:
            label = self._file_info_labels["sizeLabel"]
            maya_files = ftp_info.get("maya_files", [])
            if maya_files:
                # Maya: 라벨에 전체 파일명 표시 (줄바꿈) + 개수
                file_names = []
                for f in maya_files[:3]:  # 최대 3개
                    file_names.append(f)

                maya_text = f"Maya: ({len(maya_files)}개)\n  " + "\n  ".join(file_names)
                label.setText(maya_text)
                # 사이드바 크기 고정 유지 - 텍스트가 레이아웃 확장 안함
                label.setWordWrap(False)
                label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            else:
                label.setText("Maya:")

        # sizeValue 숨김 (sizeLabel이 전체 너비 사용)
        if "sizeValue" in self._file_info_labels:
            self._file_info_labels["sizeValue"].setText("")
            self._file_info_labels["sizeValue"].hide()

        # Status 배지
        if "statusBadge" in self._file_info_labels:
            badge = self._file_info_labels["statusBadge"]
            if isinstance(badge, QPushButton):
                badge.setText(status or "-")
                badge.setStyleSheet(self._get_status_badge_style(status))

        # Modified = 최신 입고 날짜의 파일 수정일
        if "modifiedLabel" in self._file_info_labels:
            self._file_info_labels["modifiedLabel"].setText("Proxy:")
        if "modifiedValue" in self._file_info_labels:
            has_proxy = ftp_info.get("has_proxy", False)
            has_sourceimages = ftp_info.get("has_sourceimages", False)

            proxy_status = []
            if has_proxy:
                proxy_status.append("✓ Proxy")
            if has_sourceimages:
                proxy_status.append("✓ Tex")

            if proxy_status:
                self._file_info_labels["modifiedValue"].setText(" / ".join(proxy_status))
                self._file_info_labels["modifiedValue"].setStyleSheet(
                    "color: #10b981; font-size: 13px;"
                )
            else:
                self._file_info_labels["modifiedValue"].setText("-")
                self._file_info_labels["modifiedValue"].setStyleSheet(
                    "color: #94a3b8; font-size: 13px;"
                )

    def _get_type_display(self, asset_type: str) -> str:
        """타입 표시명 변환"""
        type_map = {
            "bg": "Background",
            "ch": "Character",
            "pr": "Prop",
            "cam": "Camera",
            "cha": "Character",
            "prop": "Prop",
            "env": "Environment",
        }
        return type_map.get(asset_type, asset_type or "-")

    def _get_type_color(self, asset_type: str) -> str:
        """타입별 컬러"""
        color_map = {
            "bg": "#60a5fa",      # 파랑
            "ch": "#f472b6",      # 핑크
            "cha": "#f472b6",
            "pr": "#fbbf24",      # 노랑
            "prop": "#fbbf24",
            "cam": "#a78bfa",     # 보라
            "env": "#34d399",     # 초록
        }
        return color_map.get(asset_type, "#94a3b8")

    def _get_status_badge_style(self, status: str) -> str:
        """상태별 배지 스타일"""
        base_style = "border: none; border-radius: 4px; font-weight: bold; font-size: 12px; "
        status_colors = {
            "new": "background-color: #eab308; color: #1e293b;",  # 노랑
            "wait": "background-color: #6b7280; color: #e2e8f0;",  # 회색
            "None": "background-color: #374151; color: #9ca3af;",  # 어두운 회색
            "done": "background-color: #10b981; color: #1e293b;",  # 녹색
        }
        color = status_colors.get(status, "background-color: #3b82f6; color: #e2e8f0;")
        return base_style + color


def setup_sidebar_controllers(window: "QMainWindow", trees: list) -> list:
    """
    모든 탭에 대한 사이드바 컨트롤러 설정

    Args:
        window: 메인 윈도우
        trees: 각 탭의 트리 위젯 리스트

    Returns:
        생성된 SidebarController 리스트
    """
    controllers = []

    for idx, tree in enumerate(trees):
        if tree:
            controller = SidebarController(window, idx)
            controller.connect_tree(tree)
            controllers.append(controller)
            print(f"✓ Tab {idx + 1} 사이드바 컨트롤러 연결")

    # FTP 데이터 미리 로드
    ftp_service = get_ftp_data_service()
    ftp_service.load_distribution_data()

    return controllers
