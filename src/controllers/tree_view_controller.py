#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tree view와 history table을 관리하는 컨트롤러
각 탭에 대한 QTreeWidget을 캡슐화하여 MVC Controller 역할을 분리
"""

from pathlib import Path
import getpass
import os
import subprocess
from typing import Callable, Dict, List, Optional, Tuple

from src.services.xproxy_processor import convert_xproxy_to_backup, backup_file

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, QThread, Signal
from PySide6.QtGui import QBrush, QColor, QIcon, QLinearGradient, QMovie, QPen
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QVBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QProgressBar,
    QSizePolicy,
    QTreeWidgetItem,
    QTableView,
    QWidget,
    QPushButton,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QStyle,
    QFileDialog,
)


class CopyWorkerThread(QThread):
    """백그라운드에서 X_Master 복사를 실행하는 워커 스레드"""
    finished = Signal(bool, list)  # (성공여부, 명령어목록)
    progress = Signal(int, int, str)  # (현재, 전체, 현재파일명)

    def __init__(self, scene_description: str, asset_type: str, ftp_date: str):
        super().__init__()
        self.scene_description = scene_description
        self.asset_type = asset_type
        self.ftp_date = ftp_date

    def run(self):
        from src.services.xmaster_copy_service import execute_xmaster_copy_with_progress
        try:
            success, commands = execute_xmaster_copy_with_progress(
                scene_description=self.scene_description,
                asset_type=self.asset_type,
                ftp_date=self.ftp_date,
                progress_callback=lambda cur, total, name: self.progress.emit(cur, total, name)
            )
            self.finished.emit(success, commands)
        except Exception as e:
            print(f"✗ 복사 스레드 오류: {e}")
            import traceback
            traceback.print_exc()
            self.finished.emit(False, [])


class HighlightColumnDelegate(QStyledItemDelegate):
    """X_PROXY(6), X_MASTER(7) 컬럼에 배경색을 그리는 Delegate

    QSS 스타일시트가 item.setBackground()를 오버라이드하기 때문에,
    paint() 메서드에서 직접 배경색을 그려야 합니다.
    """

    # 하이라이트 대상 컬럼
    HIGHLIGHT_COLUMNS = {6, 7}  # X_PROXY, X_MASTER
    BORDER_RADIUS = 14  # 둥근 모서리 반지름 (더 둥글게)

    # 구분을 위한 마커 색상 (setBackground에서 사용)
    MARKER_GREEN = QColor("#00FF00")   # 녹색 마커
    MARKER_BLUE = QColor("#0000FF")    # 파란색 마커

    def paint(self, painter, option, index):
        """셀을 그릴 때 배경색을 먼저 그림 (그라데이션 + 아웃라인 + 둥근 모서리 + 호버 효과)"""
        column = index.column()

        if column in self.HIGHLIGHT_COLUMNS:
            # Qt.BackgroundRole에서 배경색 가져오기
            bg_color = index.data(Qt.BackgroundRole)
            if bg_color and isinstance(bg_color, QBrush):
                color = bg_color.color()
                # 투명이 아닌 경우에만 배경 그리기
                if color.alpha() > 0:
                    painter.save()
                    painter.setRenderHint(painter.RenderHint.Antialiasing, True)

                    # 마우스 오버 상태 확인
                    is_hovered = bool(option.state & QStyle.State_MouseOver)

                    # 녹색 계열인지 파란색 계열인지 확인 (green 값으로 구분)
                    is_green = color.green() > color.blue()

                    # 셀 내부에 약간의 마진을 주고 둥근 사각형 그리기
                    rect = option.rect.adjusted(2, 3, -2, -3)

                    # 대각선 그라데이션 생성 (workflowCard_green 스타일)
                    gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())

                    if is_green:
                        # 선택된 상태 (파란색 그라데이션 - projectCard 스타일)
                        if is_hovered:
                            # 호버 시 더 밝은 파란색 그라데이션
                            gradient.setColorAt(0, QColor(30, 58, 138, 140))    # 진한 파란색 (0.55)
                            gradient.setColorAt(1, QColor(29, 78, 216, 90))     # 밝은 파란색 (0.35)
                            border_color = QColor(59, 130, 246, 180)            # rgba(59, 130, 246, 0.7)
                        else:
                            # 기본 파란색 그라데이션 (projectCard 스타일과 동일)
                            gradient.setColorAt(0, QColor(30, 58, 138, 102))    # rgba(30, 58, 138, 0.4)
                            gradient.setColorAt(1, QColor(29, 78, 216, 64))     # rgba(29, 78, 216, 0.25)
                            border_color = QColor(59, 130, 246, 128)            # rgba(59, 130, 246, 0.5)
                    else:
                        # 선택되지 않은 상태 (파란색 그라데이션 - 거의 투명)
                        if is_hovered:
                            # 호버 시 살짝 보이는 파란색 그라데이션
                            gradient.setColorAt(0, QColor(59, 130, 246, 50))    # 파란색
                            gradient.setColorAt(1, QColor(96, 165, 250, 35))    # 밝은 파란색
                            border_color = QColor(59, 130, 246, 80)             # 테두리
                        else:
                            # 기본 - 거의 투명
                            gradient.setColorAt(0, QColor(59, 130, 246, 15))    # 거의 투명
                            gradient.setColorAt(1, QColor(96, 165, 250, 10))    # 더 투명
                            border_color = QColor(59, 130, 246, 25)             # 거의 안보이는 테두리

                    # 배경 그라데이션 그리기
                    painter.setBrush(gradient)
                    painter.setPen(Qt.NoPen)
                    painter.drawRoundedRect(rect, self.BORDER_RADIUS, self.BORDER_RADIUS)

                    # 아웃라인(테두리) 그리기
                    pen = QPen(border_color)
                    pen.setWidth(2)
                    painter.setPen(pen)
                    painter.setBrush(Qt.NoBrush)
                    painter.drawRoundedRect(rect, self.BORDER_RADIUS, self.BORDER_RADIUS)

                    painter.restore()

        # 기본 그리기 (텍스트 등)
        super().paint(painter, option, index)


class CopyProgressDialog(QDialog):
    """복사 진행 중 표시되는 다이얼로그"""

    def __init__(self, asset_name: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("복사 중...")
        self.setFixedSize(350, 280)
        self.setModal(True)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)

        # 다크 테마 스타일
        self.setStyleSheet("""
            QDialog {
                background-color: #1e293b;
                border: 2px solid #3b82f6;
                border-radius: 12px;
            }
            QLabel {
                color: #f1f5f9;
                font-size: 13px;
            }
            QLabel#titleLabel {
                font-size: 16px;
                font-weight: bold;
                color: #60a5fa;
            }
            QLabel#assetLabel {
                font-size: 11px;
                color: #94a3b8;
            }
            QLabel#progressLabel {
                font-size: 12px;
                color: #94a3b8;
            }
            QLabel#completedLabel {
                font-size: 24px;
                font-weight: bold;
                color: #fbbf24;
            }
            QProgressBar {
                border: 1px solid #475569;
                border-radius: 6px;
                background-color: #334155;
                height: 16px;
                text-align: center;
                color: #f1f5f9;
                font-size: 11px;
            }
            QProgressBar::chunk {
                background-color: #3b82f6;
                border-radius: 5px;
            }
            QPushButton#completeButton {
                background-color: #fbbf24;
                color: #1e293b;
                font-size: 14px;
                font-weight: bold;
                padding: 10px 30px;
                border-radius: 8px;
                border: none;
            }
            QPushButton#completeButton:hover {
                background-color: #f59e0b;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(8)

        # 타이틀
        self.title_label = QLabel("X_Master 복사 중...")
        self.title_label.setObjectName("titleLabel")
        self.title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title_label)

        # Arrow 애니메이션 / 완료 텍스트 컨테이너
        self.anim_label = QLabel()
        self.anim_label.setFixedSize(48, 48)
        self.anim_label.setAlignment(Qt.AlignCenter)

        # GIF 로드
        project_root = Path(__file__).parent.parent.parent
        gif_path = project_root / "ui" / "lottie" / "red_arrows_transparent.gif"
        if gif_path.exists():
            self.movie = QMovie(str(gif_path))
            self.movie.setScaledSize(self.anim_label.size())
            self.anim_label.setMovie(self.movie)
            self.movie.start()

        # 애니메이션 중앙 정렬
        anim_container = QHBoxLayout()
        anim_container.addStretch()
        anim_container.addWidget(self.anim_label)
        anim_container.addStretch()
        layout.addLayout(anim_container)

        # 에셋 이름
        self.asset_label = QLabel(asset_name)
        self.asset_label.setObjectName("assetLabel")
        self.asset_label.setAlignment(Qt.AlignCenter)
        self.asset_label.setWordWrap(True)
        layout.addWidget(self.asset_label)

        layout.addStretch()

        # 진행 상태 레이블 (파일 수)
        self.progress_label = QLabel("준비 중...")
        self.progress_label.setObjectName("progressLabel")
        self.progress_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.progress_label)

        # 프로그레스바 (맨 아래)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%p%")
        layout.addWidget(self.progress_bar)

        # 완료 버튼 (처음에는 숨김)
        self.complete_button = QPushButton("완료")
        self.complete_button.setObjectName("completeButton")
        self.complete_button.setFixedHeight(40)
        self.complete_button.clicked.connect(self.accept)
        self.complete_button.hide()

        button_container = QHBoxLayout()
        button_container.addStretch()
        button_container.addWidget(self.complete_button)
        button_container.addStretch()
        layout.addLayout(button_container)

    def update_progress(self, current: int, total: int, filename: str = ""):
        """진행률 업데이트"""
        if total > 0:
            percent = int((current / total) * 100)
            self.progress_bar.setValue(percent)
            self.progress_label.setText(f"{current} / {total} 파일")
        else:
            self.progress_bar.setValue(0)
            self.progress_label.setText("파일 목록 확인 중...")

    def show_completed(self):
        """복사 완료 상태로 전환"""
        # 애니메이션 멈추고 "완료" 텍스트로 교체
        if hasattr(self, 'movie'):
            self.movie.stop()

        self.anim_label.setMovie(None)
        self.anim_label.setText("✓")
        self.anim_label.setFixedSize(48, 48)
        self.anim_label.setStyleSheet("""
            font-size: 32px;
            font-weight: bold;
            color: #22c55e;
        """)

        # 프로그레스바 100%
        self.progress_bar.setValue(100)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #22c55e;
                border-radius: 6px;
                background-color: #334155;
                height: 16px;
                text-align: center;
                color: #f1f5f9;
                font-size: 11px;
            }
            QProgressBar::chunk {
                background-color: #22c55e;
                border-radius: 5px;
            }
        """)

        # 타이틀 변경
        self.title_label.setText("X_Master 복사 완료!")
        self.title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #22c55e;")

        # 진행 레이블 변경
        self.progress_label.setText("모든 파일 복사 완료")
        self.progress_label.setStyleSheet("color: #22c55e;")

        # 테두리 색상 변경 (파란색 → 녹색)
        self.setStyleSheet(self.styleSheet().replace("#3b82f6", "#22c55e"))

        # 완료 버튼 표시
        self.complete_button.show()

    def closeEvent(self, event):
        if hasattr(self, 'movie'):
            self.movie.stop()
        super().closeEvent(event)

from src.models.history_model import HistoryTableModel
from src.models.task_repository import TaskRepository


class DragCheckFilter(QObject):
    def __init__(self, controller):
        super().__init__(controller.tree.viewport())
        self.controller = controller
        self.active = False
        self.last_item = None
        self.start_row = -1
        self.last_row = -1
        self.toggled_state = Qt.Checked

    def _item_row(self, item):
        index = self.controller.tree.indexFromItem(item)
        return index.row() if index.isValid() else -1

    def _apply_check_state(self, item, state):
        if not item:
            return
        item.setCheckState(0, state)
        self.controller.tree.setCurrentItem(item)
        self.controller._notify_check_changed()

    def start_drag_from_item(self, item):
        if not item:
            return
        self.active = True
        self.last_item = item
        self.last_row = self._item_row(item)
        self.start_row = self.last_row
        current_state = item.checkState(0)
        self.toggled_state = Qt.Unchecked if current_state == Qt.Checked else Qt.Checked

    def reset(self):
        self.active = False
        self.last_item = None
        self.start_row = -1
        self.last_row = -1

    def eventFilter(self, obj, event):
        if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            item = self.controller.tree.itemAt(event.pos())
            if item:
                # 클릭된 컬럼 인덱스 확인
                column = self.controller.tree.header().logicalIndexAt(event.pos().x())

                # 컬럼 0번(체크박스 컬럼)일 때만 체크 상태 토글
                if column == 0:
                    self.start_drag_from_item(item)
                    self._apply_check_state(item, self.toggled_state)
                    event.accept()
                    return True
            return False  # 다른 컬럼은 기본 동작
        elif event.type() == QEvent.MouseMove and self.active:
            if event.buttons() & Qt.LeftButton:
                item = self.controller.tree.itemAt(event.pos())
                if not item or item is self.last_item:
                    return False
                current_row = self._item_row(item)
                if self.start_row < 0 or current_row <= self.start_row:
                    return False
                self._apply_check_state(item, self.toggled_state)
                self.last_row = current_row
                self.last_item = item
                event.accept()
                return True
        elif event.type() == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton:
            if self.active:
                self.reset()
                event.accept()
                return True
        return False


class TreeViewController:
    BLUE_BUTTON_STYLE = """
    QPushButton {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(59, 130, 246, 0.25),
                    stop:1 rgba(37, 99, 235, 0.18));
        border: none;
        border-radius: 8px;
        color: #93c5fd;
        padding: 6px 12px;
        font-size: 11px;
        font-weight: bold;
        min-width: 80px;
        max-width: 80px;
    }
    QPushButton:hover {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(59, 130, 246, 0.4),
                    stop:1 rgba(37, 99, 235, 0.3));
    }
    QPushButton:pressed, QPushButton:focus {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(59, 130, 246, 0.25),
                    stop:1 rgba(37, 99, 235, 0.18));
        outline: none;
    }
    """

    YELLOW_BUTTON_STYLE = """
    QPushButton {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(132, 204, 22, 0.8),
                    stop:1 rgba(34, 197, 94, 0.8));
        border: none;
        border-radius: 8px;
        color: #dcfce7;
        padding: 6px 12px;
        font-size: 11px;
        font-weight: bold;
        min-width: 80px;
        max-width: 80px;
    }
    QPushButton:hover {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(132, 204, 22, 0.9),
                    stop:1 rgba(34, 197, 94, 0.9));
    }
    QPushButton:pressed, QPushButton:focus {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(132, 204, 22, 0.8),
                    stop:1 rgba(34, 197, 94, 0.8));
        outline: none;
    }
    """

    BUTTON_STYLE_MAP = {
        "default": BLUE_BUTTON_STYLE,
        "highlight": YELLOW_BUTTON_STYLE,
    }

    """Tree/History 전환과 필터 적용을 담당하는 컨트롤러"""

    STATUS_COLORS = {
        # 3단계 상태 시스템 (소문자)
        "None": "#9ca3af",       # 회색: scene_description 없음 (데이터 미완성)
        "wait": "#3b82f6",       # 파란색: scene_description 있지만 FTP 매칭 안됨
        "new": "#f59e0b",        # 노란색: scene_description 있고 FTP 매칭됨

        # 렌더팜 상태 (기존 유지)
        "X_PROXY": "#10b981",    # 초록색: 렌더팜 검수와 복사 완료
        "X_MASTER": "#22c55e",   # 밝은 초록색: X_MASTER 폴더로 복사 완료
        ">>>": "#ef4444",        # 빨간색: 렌더링 중

        # 대소문자 호환 (하위 호환성)
        "NEW": "#3b82f6",        # new와 동일
    }

    STATUS_ICON = Path(__file__).resolve().parents[2] / "ui" / "icon" / "rightChevron.svg"

    def __init__(self, tree_widget, tab_index: int, task_repository: TaskRepository, tool_user: Optional[str] = None):
        self.tree = tree_widget
        self.tab_index = tab_index
        self.current_filter = "all"
        self.history_table = None
        self.history_model = None
        self.filter_controller = None
        self.task_repository = task_repository
        self.tool_user = tool_user or getpass.getuser()
        self._scene_lookup: Dict[str, QTreeWidgetItem] = {}
        self.on_xmaster_copy_completed = None  # X_Master Copy 완료 시 호출될 콜백
        self.on_xproxy_job_started = None  # X_Proxy 작업 시작 시 호출될 콜백
        self._setup_tree_styling()
        if self.tree:
            self._drag_filter = DragCheckFilter(self)
            self.tree.viewport().installEventFilter(self._drag_filter)

    def _setup_tree_styling(self):
        if not self.tree:
            return

        # 모든 헤더를 좌측 정렬로 설정
        header = self.tree.header()
        if header:
            header.setDefaultAlignment(Qt.AlignLeft)

        # 헤더 클릭으로 정렬 기능 활성화
        self.tree.setSortingEnabled(True)

        # 기본 정렬: FILE NAME 컬럼 (인덱스 1) 오름차순
        self.tree.sortByColumn(1, Qt.AscendingOrder)

        # 자동 스크롤 비활성화
        self.tree.setAutoScroll(False)

        # X_PROXY/X_MASTER 컬럼: 컬럼 기반 표시 (버튼 대신 텍스트+배경색)
        # QSS가 item.setBackground()를 오버라이드하므로 delegate에서 직접 배경색을 그림
        self._highlight_delegate = HighlightColumnDelegate(self.tree)
        self.tree.setItemDelegate(self._highlight_delegate)

        # 마우스 오버 효과를 위한 마우스 트래킹 활성화
        self.tree.setMouseTracking(True)
        self.tree.viewport().setMouseTracking(True)

        # 우클릭 컨텍스트 메뉴 설정
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)

        # Progress 컬럼 클릭 시 팝업 표시
        self.tree.itemClicked.connect(self._on_item_clicked)

        # X_PROXY, X_MASTER 컬럼 넓이 동일하게 고정
        header = self.tree.header()
        header.setSectionResizeMode(6, QHeaderView.Fixed)  # X_PROXY
        header.setSectionResizeMode(7, QHeaderView.Fixed)  # X_MASTER
        self.tree.setColumnWidth(6, 90)  # X_PROXY
        self.tree.setColumnWidth(7, 90)  # X_MASTER

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int):
        """아이템 클릭 시 처리
        - ASSET NAME 컬럼(1번): 클립보드 복사
        - X_PROXY 컬럼(6번): X_Proxy 다이얼로그 표시
        - X_MASTER 컬럼(7번): X_Master 다이얼로그 표시
        - Progress 컬럼(8번): 팝업으로 내용 표시
        """
        ASSET_NAME_COLUMN = 1
        X_PROXY_COLUMN = 6
        X_MASTER_COLUMN = 7
        PROGRESS_COLUMN = 8

        # ASSET NAME 컬럼 클릭 시 클립보드 복사
        if column == ASSET_NAME_COLUMN:
            asset_name = item.text(column)
            if asset_name:
                QApplication.clipboard().setText(asset_name)
                print(f"✓ 클립보드 복사: {asset_name}")
            return

        # X_PROXY 컬럼 클릭 시 다이얼로그 표시
        if column == X_PROXY_COLUMN:
            self._on_column_clicked(item, "X_PROXY")
            return

        # X_MASTER 컬럼 클릭 시 다이얼로그 표시
        if column == X_MASTER_COLUMN:
            self._on_column_clicked(item, "X_MASTER")
            return

        if column != PROGRESS_COLUMN:
            return

        text = item.text(column)
        if not text or text.strip() == "":
            return

        # 첫 번째 줄에서 -> 뒤의 마지막 텍스트 추출
        first_line = text.split("\n")[0].strip()
        if "->" in first_line:
            title_text = first_line.split("->")[-1].strip()
        else:
            title_text = first_line

        # 팝업 다이얼로그 생성 (success_popup 스타일)
        from PySide6.QtCore import Qt

        # 텍스트 줄 수에 따라 높이 계산
        line_count = text.count("\n") + 1
        base_height = 160  # 기본 높이 (제목 + 버튼)
        line_height = 22   # 줄당 높이
        calculated_height = base_height + (line_count * line_height)
        dialog_height = max(180, min(calculated_height, 400))  # 최소 180, 최대 400

        dialog = QDialog(self.tree)
        dialog.setWindowTitle("Progress")
        dialog.setFixedSize(450, dialog_height)
        dialog.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        dialog.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(15, 23, 42, 0.95),
                            stop:1 rgba(15, 23, 42, 0.95));
                border: 2px solid rgba(59, 130, 246, 0.4);
                border-radius: 16px;
            }
            QLabel {
                color: #93c5fd;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton {
                border: 1px solid rgba(148, 163, 184, 0.4);
                border-radius: 10px;
                padding: 10px 18px;
                font-size: 14px;
                font-weight: bold;
                min-width: 80px;
                color: #f8fafc;
            }
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        # 제목 (-> 뒤의 마지막 텍스트)
        title_label = QLabel(f"📋 {title_text}")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 15px; font-weight: bold; color: #e2e8f0;")
        layout.addWidget(title_label)

        # 내용
        message_label = QLabel(text)
        message_label.setAlignment(Qt.AlignCenter)
        message_label.setWordWrap(True)
        layout.addWidget(message_label)

        # 버튼
        button_layout = QHBoxLayout()
        button_layout.addStretch(1)

        ok_btn = QPushButton("OK")
        ok_btn.setStyleSheet("background-color: rgba(59, 130, 246, 0.9);")
        ok_btn.clicked.connect(dialog.accept)
        ok_btn.setCursor(Qt.PointingHandCursor)
        button_layout.addWidget(ok_btn)

        button_layout.addStretch(1)
        layout.addLayout(button_layout)

        dialog.exec()

    def _show_context_menu(self, position):
        """우클릭 컨텍스트 메뉴 표시"""
        item = self.tree.itemAt(position)
        if not item:
            return

        # 선택된 아이템의 정보 추출
        scene_description = self._get_scene_description(item)
        asset_type = self._get_asset_type(item)
        ftp_date = item.text(4)  # DATE 컬럼

        if not scene_description or scene_description == "-":
            print("⚠ scene_description이 없어 폴더를 열 수 없습니다")
            return

        # 컨텍스트 메뉴 생성
        menu = QMenu(self.tree)
        menu.setStyleSheet("""
            QMenu {
                background-color: rgba(30, 41, 59, 0.95);
                border: 1px solid rgba(71, 85, 105, 0.5);
                border-radius: 8px;
                padding: 8px 4px;
            }
            QMenu::item {
                background-color: transparent;
                color: #e2e8f0;
                padding: 10px 24px;
                margin: 2px 4px;
                border-radius: 6px;
                font-size: 13px;
                font-weight: 500;
            }
            QMenu::item:selected {
                background-color: rgba(59, 130, 246, 0.3);
                color: #93c5fd;
            }
            QMenu::separator {
                height: 1px;
                background-color: rgba(71, 85, 105, 0.5);
                margin: 6px 12px;
            }
        """)

        # FTP 폴더 열기 (날짜가 있을 때만)
        if ftp_date and ftp_date != "-":
            ftp_action = menu.addAction(f"📂 FTP 폴더 열기 ({ftp_date})")
            ftp_action.triggered.connect(
                lambda: self._open_ftp_folder(scene_description, ftp_date)
            )

        menu.addSeparator()

        # X_Proxy 폴더 열기
        xproxy_action = menu.addAction("📁 X_Proxy 폴더 열기")
        xproxy_action.triggered.connect(
            lambda: self._open_xproxy_folder(scene_description, asset_type, "x_proxy")
        )

        # X_Master 폴더 열기
        xmaster_action = menu.addAction("📁 X_Master 폴더 열기")
        xmaster_action.triggered.connect(
            lambda: self._open_xproxy_folder(scene_description, asset_type, "x_master")
        )
        
        menu.addSeparator()
        
        # XGen Guide 폴더 열기
        xgen_guide_action = menu.addAction("📂 XGen Guide 폴더 열기")
        xgen_guide_action.triggered.connect(
            lambda: self._open_xgen_guide_folder(scene_description, asset_type)
        )
        
        # Maya Import
        maya_import_action = menu.addAction("🎬 Maya 파일 Import")
        maya_import_action.triggered.connect(
            lambda: self._import_maya_file(scene_description, asset_type)
        )

        menu.addSeparator()

        # ShotGrid 에셋 페이지 열기
        asset_code = self._get_asset_code(item)
        asset_id = item.data(1, Qt.UserRole + 1)  # 저장된 ShotGrid Asset ID 가져오기
        shotgrid_action = menu.addAction("🔗 ShotGrid 에셋 페이지 열기")
        shotgrid_action.triggered.connect(
            lambda: self._open_shotgrid_asset_page(asset_code, asset_id)
        )

        # 메뉴 표시
        menu.exec(self.tree.viewport().mapToGlobal(position))

    def _open_ftp_folder(self, scene_description: str, ftp_date: str):
        """FTP 폴더 열기 (날짜 폴더까지만)"""
        # FTP 폴더 경로: /show/TPM2/management/data/ftp/X/p46_tpmovie/{날짜}/
        ftp_path = f"/show/TPM2/management/data/ftp/X/p46_tpmovie/{ftp_date}"

        if os.path.exists(ftp_path):
            print(f"📂 FTP 폴더 열기: {ftp_path}")
            subprocess.Popen(["xdg-open", ftp_path])
        else:
            print(f"⚠ FTP 폴더가 존재하지 않습니다: {ftp_path}")
            self._show_error_popup(f"폴더가 존재하지 않습니다:\n{ftp_path}")

    def _open_xproxy_folder(self, scene_description: str, asset_type: str, target: str):
        """X_Proxy 또는 X_Master 폴더 열기"""
        # scene_description에서 type 추론 (가장 정확함)
        if scene_description.startswith("tp_b"):
            type_short = "bg"
        elif scene_description.startswith("tp_c"):
            type_short = "ch"
        elif scene_description.startswith("tp_p"):
            type_short = "pr"
        elif scene_description.startswith("mastercam"):
            type_short = "cam"
        else:
            # Asset type 매핑: cha → ch, prop → pr, env → bg
            type_mapping = {
                "cha": "ch",
                "prop": "pr",
                "env": "bg",
                "cam": "cam",
            }
            type_short = type_mapping.get(asset_type, asset_type)

        if target == "x_proxy":
            base = "/show/TPM2/X_proxy/p46_tpmovie/master"
        else:  # x_master
            base = "/show/TPM2/X/p46_tpmovie/master"

        folder_path = f"{base}/{type_short}/{scene_description}"

        if os.path.exists(folder_path):
            print(f"📁 {target.upper()} 폴더 열기: {folder_path}")
            subprocess.Popen(["xdg-open", folder_path])
        else:
            # 상위 폴더(type 폴더) 열기 시도
            type_folder = f"{base}/{type_short}"
            if os.path.exists(type_folder):
                print(f"📁 {target.upper()} 타입 폴더 열기: {type_folder}")
                subprocess.Popen(["xdg-open", type_folder])
            else:
                print(f"⚠ 폴더가 존재하지 않습니다: {folder_path}")
                self._show_error_popup(f"폴더가 존재하지 않습니다:\n{folder_path}")
    
    def _open_xgen_guide_folder(self, scene_description: str, asset_type: str):
        """XGen Guide 폴더 열기"""
        # scene_description에서 type 추론
        if scene_description.startswith("tp_b"):
            type_short = "bg"
        elif scene_description.startswith("tp_c"):
            type_short = "ch"
        elif scene_description.startswith("tp_p"):
            type_short = "pr"
        elif scene_description.startswith("mastercam"):
            type_short = "cam"
        else:
            type_mapping = {
                "cha": "ch",
                "prop": "pr",
                "env": "bg",
                "cam": "cam",
            }
            type_short = type_mapping.get(asset_type, asset_type)
        
        # XGen Guide 폴더 경로: /show/TPM2/X/p46_tpmovie/master/{type}/{asset}/xgen_guide
        xgen_path = f"/show/TPM2/X/p46_tpmovie/master/{type_short}/{scene_description}/xgen_guide"
        
        if os.path.exists(xgen_path):
            print(f"📂 XGen Guide 폴더 열기: {xgen_path}")
            subprocess.Popen(["xdg-open", xgen_path])
        else:
            print(f"⚠ XGen Guide 폴더가 존재하지 않습니다: {xgen_path}")
            self._show_error_popup(f"XGen Guide 폴더가 존재하지 않습니다:\n{xgen_path}")
    
    def _import_maya_file(self, scene_description: str, asset_type: str):
        """Maya 파일 선택 및 Import 다이얼로그"""
        # scene_description에서 type 추론
        if scene_description.startswith("tp_b"):
            type_short = "bg"
        elif scene_description.startswith("tp_c"):
            type_short = "ch"
        elif scene_description.startswith("tp_p"):
            type_short = "pr"
        elif scene_description.startswith("mastercam"):
            type_short = "cam"
        else:
            type_mapping = {
                "cha": "ch",
                "prop": "pr",
                "env": "bg",
                "cam": "cam",
            }
            type_short = type_mapping.get(asset_type, asset_type)
        
        # XGen Guide 폴더 경로
        xgen_path = f"/show/TPM2/X/p46_tpmovie/master/{type_short}/{scene_description}/xgen_guide"
        
        if not os.path.exists(xgen_path):
            self._show_error_popup(f"XGen Guide 폴더가 존재하지 않습니다:\n{xgen_path}")
            return
        
        # 파일 선택 다이얼로그
        file_dialog = QFileDialog(self.tree)
        file_dialog.setWindowTitle("Maya 파일 선택")
        file_dialog.setDirectory(xgen_path)
        file_dialog.setNameFilter("Maya Files (*.ma *.mb)")
        file_dialog.setFileMode(QFileDialog.ExistingFile)
        
        if file_dialog.exec():
            selected_files = file_dialog.selectedFiles()
            if selected_files:
                maya_file = selected_files[0]
                self._execute_maya_import(maya_file)
    
    def _execute_maya_import(self, file_path: str):
        """Maya에서 파일 import 실행"""
        try:
            # Maya Python 스크립트 생성
            import_script = f'''
import maya.cmds as cmds

# 파일 import
file_path = r"{file_path}"
print("Maya Import: " + file_path)

try:
    cmds.file(file_path, i=True, type="mayaAscii" if file_path.endswith(".ma") else "mayaBinary", ignoreVersion=True)
    print("✓ Import 완료: " + file_path)
except Exception as e:
    print("✗ Import 실패: " + str(e))
'''
            
            # 임시 스크립트 파일 생성
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(import_script)
                script_path = f.name
            
            # Maya commandPort로 스크립트 실행
            import socket
            maya_port = 7001  # Maya commandPort 기본 포트
            
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.connect(('localhost', maya_port))
                
                # 스크립트 실행 명령 전송
                command = f'python("execfile(r\\"{script_path}\\")")\n'
                sock.send(command.encode())
                
                # 응답 받기
                response = sock.recv(4096).decode()
                print(f"Maya 응답: {response}")
                
                sock.close()
                
                # 성공 메시지
                self._show_success_popup(f"Maya Import 명령이 전송되었습니다:\n{os.path.basename(file_path)}")
                
            except socket.error as e:
                print(f"Maya 연결 실패: {e}")
                self._show_error_popup(f"Maya에 연결할 수 없습니다.\ncommandPort 7001이 열려있는지 확인하세요.")
            
            finally:
                # 임시 파일 삭제
                if os.path.exists(script_path):
                    os.remove(script_path)
                    
        except Exception as e:
            print(f"Maya Import 오류: {e}")
            self._show_error_popup(f"Maya Import 중 오류 발생:\n{str(e)}")

    def _open_shotgrid_asset_page(self, asset_code: str, asset_id: int = None):
        """ShotGrid 에셋 페이지 열기

        Args:
            asset_code: 에셋 코드 (fallback 조회용)
            asset_id: ShotGrid Asset ID (직접 전달된 경우 API 조회 없이 사용)
        """
        import webbrowser

        # asset_id가 직접 전달된 경우 바로 사용
        if asset_id:
            shotgrid_url = f"https://m83.shotgunstudio.com/page/37668#Asset_{asset_id}"
            print(f"🔗 ShotGrid 에셋 페이지 열기: {shotgrid_url}")
            webbrowser.open(shotgrid_url)
            return

        # asset_id가 없으면 ShotGrid에서 조회 (fallback)
        if not asset_code:
            print("⚠ asset_code가 없어 ShotGrid 페이지를 열 수 없습니다")
            return

        try:
            from src.services.service_initializer import get_service_initializer
            service_initializer = get_service_initializer()
            shotgun_service = service_initializer.get_shotgun_service()
            asset_data = shotgun_service.get_asset_vtool_fields(asset_code)

            if not asset_data:
                print(f"⚠ Asset {asset_code}를 ShotGrid에서 찾을 수 없습니다")
                self._show_error_popup(f"ShotGrid에서 에셋을 찾을 수 없습니다:\n{asset_code}")
                return

            asset_id = asset_data.get('id')
            if not asset_id:
                print(f"⚠ Asset {asset_code}의 ID를 가져올 수 없습니다")
                return

            shotgrid_url = f"https://m83.shotgunstudio.com/page/37668#Asset_{asset_id}"
            print(f"🔗 ShotGrid 에셋 페이지 열기: {shotgrid_url}")
            webbrowser.open(shotgrid_url)

        except Exception as e:
            print(f"✗ ShotGrid 페이지 열기 실패: {e}")
            import traceback
            traceback.print_exc()

    def get_checked_asset_codes(self) -> list:
        """
        체크박스로 선택된 에셋 코드 리스트 반환

        Returns:
            list: 선택된 에셋 코드 리스트
        """
        if not self.tree:
            return []

        checked_assets = []
        for idx in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(idx)
            if not item:
                continue

            # 체크박스 선택 여부 확인
            if item.checkState(0) == Qt.Checked:
                # asset_code는 Column 1의 UserRole에 저장됨
                asset_code = item.data(1, Qt.UserRole)
                if asset_code:
                    checked_assets.append(asset_code)

        return checked_assets

    def set_check_changed_callback(self, callback: Callable):
        """
        체크박스 변경 시 호출될 콜백 설정

        Args:
            callback: 호출할 함수 (체크된 에셋 코드 리스트를 인자로 받음)
        """
        self._check_changed_callback = callback

    def _notify_check_changed(self):
        if self.filter_controller:
            self.filter_controller.update_file_counter_labels()

        # 체크 변경 콜백 호출
        if hasattr(self, '_check_changed_callback') and self._check_changed_callback:
            checked_assets = self.get_checked_asset_codes()
            self._check_changed_callback(checked_assets)

    def _setup_history_table(self):
        if self.history_table:
            return

        parent = self.tree.parent()
        self.history_table = QTableView(parent)
        tree_layout = parent.layout() if parent else None
        if tree_layout:
            tree_layout.addWidget(self.history_table)

        self.history_model = HistoryTableModel()
        self.history_table.setModel(self.history_model)
        self.history_table.horizontalHeader().setStretchLastSection(False)
        column_widths = [70, 120, 90, 70, 80, 90, 110, 80]
        for i, width in enumerate(column_widths):
            self.history_table.setColumnWidth(i, width)

        self.history_table.setAlternatingRowColors(False)
        self.history_table.setSelectionBehavior(QTableView.SelectRows)
        self.history_table.setSelectionMode(QTableView.SingleSelection)
        self.history_table.hide()
        print(f"✓ History table view created for tab {self.tab_index}")


    def _on_column_clicked(self, item: QTreeWidgetItem, column_type: str):
        """X_PROXY / X_MASTER 컬럼 클릭 처리 (버튼 없이 컬럼 기반)"""
        self._on_button_clicked(None, column_type, item)

    def _on_button_clicked(self, button: Optional[QPushButton], button_type: str, item: QTreeWidgetItem):
        """X_PROXY / X_MASTER 클릭으로 fileNode reference V-ray XGen Checking 팝업"""

        # X_MASTER 클릭 시 Copy 다이얼로그 표시
        if button_type == "X_MASTER":
            self._show_copy_dialog(button, button_type, item)
            return

        # X_PROXY 버튼 클릭 시 기존 다이얼로그 (Renderfarm/Local)
        dialog = QDialog(self.tree)
        dialog.setWindowTitle("fileNode reference V-ray XGen Checking!")
        dialog.setFixedSize(480, 230)
        dialog.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        dialog.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(15, 23, 42, 0.95),
                            stop:1 rgba(15, 23, 42, 0.95));
                border: 2px solid rgba(59, 130, 246, 0.4);
                border-radius: 16px;
            }
            QLabel {
                color: #e2e8f0;
                font-size: 16px;
                font-weight: 600;
            }
            QPushButton {
                border: 1px solid rgba(148, 163, 184, 0.4);
                border-radius: 10px;
                padding: 10px 18px;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
                color: #f8fafc;
            }
            QPushButton#renderButton {
                background-color: rgba(37, 99, 235, 0.9);
            }
            QPushButton#localButton {
                background-color: rgba(234, 88, 12, 0.9);
            }
            QPushButton#cancelButton {
                background-color: rgba(75, 85, 99, 0.8);
            }
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        message_label = QLabel("fileNode reference V-ray XGen Checking!")
        message_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(message_label)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(24)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("cancelButton")
        cancel_btn.clicked.connect(dialog.reject)

        render_btn = QPushButton("Renderfarm")
        render_btn.setObjectName("renderButton")
        render_btn.clicked.connect(lambda: self._handle_job_choice(dialog, button, button_type, item, "renderfarm"))

        local_btn = QPushButton("Local")
        local_btn.setObjectName("localButton")
        local_btn.clicked.connect(lambda: self._handle_job_choice(dialog, button, button_type, item, "local"))

        for w in (cancel_btn, render_btn, local_btn):
            w.setCursor(Qt.PointingHandCursor)
            w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            w.setMinimumWidth(70)
            w.setMaximumWidth(110)
            button_layout.addWidget(w)
        button_layout.addStretch(1)

        layout.addLayout(button_layout)

        dialog.exec()

    def _show_copy_dialog(self, button: QPushButton, button_type: str, item: QTreeWidgetItem):
        """X_MASTER 버튼 클릭 시 Copy 다이얼로그 표시"""
        dialog = QDialog(self.tree)
        dialog.setWindowTitle("Copy to X_Master")
        dialog.setFixedSize(480, 230)
        dialog.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        dialog.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(15, 23, 42, 0.95),
                            stop:1 rgba(15, 23, 42, 0.95));
                border: 2px solid rgba(59, 130, 246, 0.4);
                border-radius: 16px;
            }
            QLabel {
                color: #e2e8f0;
                font-size: 16px;
                font-weight: 600;
            }
            QPushButton {
                border: 1px solid rgba(148, 163, 184, 0.4);
                border-radius: 10px;
                padding: 10px 18px;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
                color: #f8fafc;
            }
            QPushButton#copyButton {
                background-color: rgba(16, 185, 129, 0.9);
            }
            QPushButton#cancelButton {
                background-color: rgba(75, 85, 99, 0.8);
            }
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        message_label = QLabel("Copy X_Proxy to X_Master?")
        message_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(message_label)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(24)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("cancelButton")
        cancel_btn.clicked.connect(dialog.reject)

        copy_btn = QPushButton("Copy")
        copy_btn.setObjectName("copyButton")
        copy_btn.clicked.connect(lambda: self._handle_copy_choice(dialog, button, button_type, item))

        for w in (cancel_btn, copy_btn):
            w.setCursor(Qt.PointingHandCursor)
            w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            w.setMinimumWidth(70)
            w.setMaximumWidth(110)

        # 가운데 정렬
        button_layout.addStretch(1)
        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(copy_btn)
        button_layout.addStretch(1)

        layout.addLayout(button_layout)

        dialog.exec()

    def _handle_copy_choice(self, dialog: QDialog, button: QPushButton, button_type: str, item: QTreeWidgetItem):
        """Copy 버튼 클릭 후 즉시 닫고 백그라운드 작업 예약"""
        dialog.accept()
        QTimer.singleShot(0, lambda: self._start_copy_job(button, button_type, item))

    def _start_copy_job(self, button: QPushButton, button_type: str, item: QTreeWidgetItem):
        """X_Master Copy 작업 시작: FTP → X (mb제외) + X_Proxy → X (mb만)"""
        from datetime import datetime

        print(f"\n📋 X_Master Copy 작업 시작")

        # scene_description과 asset_type 추출
        scene_description = self._get_scene_description(item)
        asset_type = self._get_asset_type(item)
        asset_code = self._get_asset_code(item)
        ftp_date = item.text(4)  # DATE 컬럼 (FTP 날짜)

        if not scene_description or scene_description == "-":
            print(f"✗ scene_description이 없어 복사를 진행할 수 없습니다")
            return

        if not ftp_date or ftp_date == "-":
            print(f"✗ FTP 날짜가 없어 복사를 진행할 수 없습니다")
            self._show_error_popup(f"FTP 날짜 정보가 없습니다.\n먼저 X_Proxy 작업을 진행해주세요.")
            return

        print(f"  Asset: {scene_description}")
        print(f"  Type: {asset_type}")
        print(f"  FTP Date: {ftp_date}")

        # 프로그레스 다이얼로그 표시
        self._copy_progress_dialog = CopyProgressDialog(scene_description, self.tree)
        self._copy_progress_dialog.show()

        # 복사 워커 스레드 시작
        self._copy_worker = CopyWorkerThread(scene_description, asset_type, ftp_date)
        self._copy_worker.progress.connect(self._on_copy_progress)
        self._copy_worker.finished.connect(
            lambda success, commands: self._on_copy_finished(success, commands, item, asset_code, scene_description)
        )
        self._copy_worker.start()

    def _on_copy_progress(self, current: int, total: int, filename: str):
        """복사 진행률 업데이트"""
        if hasattr(self, '_copy_progress_dialog') and self._copy_progress_dialog:
            self._copy_progress_dialog.update_progress(current, total, filename)

    def _on_copy_finished(self, success: bool, commands: list, item: QTreeWidgetItem, asset_code: str, scene_description: str):
        """복사 완료 후 처리"""
        from datetime import datetime

        if not success:
            # 실패 시 다이얼로그 닫고 에러 팝업
            if hasattr(self, '_copy_progress_dialog') and self._copy_progress_dialog:
                self._copy_progress_dialog.close()
                self._copy_progress_dialog = None
            print(f"✗ 복사 명령어 생성 실패")
            self._show_error_popup(f"복사 명령어 생성 실패:\n{scene_description}")
            return

        # 성공 시 프로그레스 다이얼로그를 완료 상태로 변경
        if hasattr(self, '_copy_progress_dialog') and self._copy_progress_dialog:
            self._copy_progress_dialog.show_completed()

        # 현재 날짜를 date(ftp) 형식으로 생성 (YYMMDD)
        current_date = datetime.now().strftime("%y%m%d")

        # 상태 업데이트: X_PROXY 버튼 초기화, X_MASTER 버튼 하이라이트
        self._reset_peer_button("X_MASTER", item)

        # X_MASTER 버튼 하이라이트 및 날짜 표시
        master_button = self.tree.itemWidget(item, 7)
        if master_button:
            self._apply_button_style(master_button, style_key="highlight")
            item.setText(7, f"{' ' * 10}{current_date}")
            print(f"✓ X_MASTER 버튼 하이라이트 및 날짜 업데이트: {current_date}")

        # STATUS 컬럼 업데이트 (애니메이션 아이콘 제거 후)
        self._clear_item_waiting(item)
        item.setText(5, "X_MASTER")
        status_color = self.STATUS_COLORS.get("X_MASTER")
        if status_color:
            item.setForeground(5, QBrush(QColor(status_color)))

        self._notify_check_changed()

        # 부모 콜백 호출 (ShotGrid 업데이트)
        if self.on_xmaster_copy_completed:
            print(f"✓ 부모 콜백 호출: on_xmaster_copy_completed({asset_code}, {current_date})")
            self.on_xmaster_copy_completed(asset_code, current_date, scene_description)

    def _show_error_popup(self, message: str):
        """오류 팝업 표시 (복사 아이콘 버튼으로 경로 복사 가능)"""
        dialog = QDialog(self.tree)
        dialog.setWindowTitle("Error")
        dialog.setFixedSize(480, 160)
        dialog.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        dialog.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(15, 23, 42, 0.95),
                            stop:1 rgba(15, 23, 42, 0.95));
                border: 2px solid rgba(239, 68, 68, 0.4);
                border-radius: 16px;
            }
            QLabel#titleLabel {
                color: #fca5a5;
                font-size: 14px;
                font-weight: 600;
            }
            QLabel#pathLabel {
                color: #94a3b8;
                font-size: 12px;
                font-weight: normal;
            }
            QPushButton {
                border: 1px solid rgba(148, 163, 184, 0.4);
                border-radius: 10px;
                padding: 10px 18px;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
                color: #f8fafc;
                background-color: rgba(239, 68, 68, 0.9);
            }
            QPushButton#copyButton {
                background-color: transparent;
                border: none;
                border-radius: 4px;
                padding: 4px;
                min-width: 24px;
                max-width: 24px;
                min-height: 24px;
                max-height: 24px;
            }
            QPushButton#copyButton:hover {
                background-color: rgba(148, 163, 184, 0.3);
            }
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 16, 24, 24)
        layout.setSpacing(12)

        # 메시지 파싱: 첫 줄은 제목, 나머지는 경로
        lines = message.split('\n')
        title_text = lines[0] if lines else message
        path_text = '\n'.join(lines[1:]) if len(lines) > 1 else ""

        # 상단: 복사 버튼 (오른쪽 정렬)
        if path_text:
            top_layout = QHBoxLayout()
            top_layout.setContentsMargins(0, 0, 0, 0)
            top_layout.addStretch(1)

            copy_btn = QPushButton()
            copy_btn.setObjectName("copyButton")
            copy_btn.setCursor(Qt.PointingHandCursor)
            copy_btn.setToolTip("경로 복사")

            # 아이콘 로드
            icon_path = Path(__file__).resolve().parents[2] / "ui" / "icon" / "copy.svg"
            if icon_path.exists():
                copy_btn.setIcon(QIcon(str(icon_path)))
                copy_btn.setIconSize(copy_btn.size())

            copy_btn.clicked.connect(lambda: self._copy_to_clipboard(path_text))
            top_layout.addWidget(copy_btn)
            layout.addLayout(top_layout)

        # 제목 라벨
        title_label = QLabel(title_text)
        title_label.setObjectName("titleLabel")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # 경로 라벨 (배경 없이 텍스트만)
        if path_text:
            path_label = QLabel(path_text)
            path_label.setObjectName("pathLabel")
            path_label.setAlignment(Qt.AlignCenter)
            path_label.setWordWrap(True)
            layout.addWidget(path_label)

        layout.addSpacing(8)

        button_layout = QHBoxLayout()
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(dialog.accept)
        ok_btn.setCursor(Qt.PointingHandCursor)
        button_layout.addStretch(1)
        button_layout.addWidget(ok_btn)
        button_layout.addStretch(1)

        layout.addLayout(button_layout)
        dialog.exec()

    def _copy_to_clipboard(self, text: str):
        """텍스트를 클립보드에 복사"""
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        print(f"📋 클립보드에 복사됨: {text}")

    def _show_success_popup(self, message: str):
        """성공 팝업 표시"""
        dialog = QDialog(self.tree)
        dialog.setWindowTitle("Success")
        dialog.setFixedSize(400, 180)
        dialog.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        dialog.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(15, 23, 42, 0.95),
                            stop:1 rgba(15, 23, 42, 0.95));
                border: 2px solid rgba(16, 185, 129, 0.4);
                border-radius: 16px;
            }
            QLabel {
                color: #6ee7b7;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton {
                border: 1px solid rgba(148, 163, 184, 0.4);
                border-radius: 10px;
                padding: 10px 18px;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
                color: #f8fafc;
                background-color: rgba(16, 185, 129, 0.9);
            }
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        message_label = QLabel(message)
        message_label.setAlignment(Qt.AlignCenter)
        message_label.setWordWrap(True)
        layout.addWidget(message_label)

        button_layout = QHBoxLayout()
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(dialog.accept)
        ok_btn.setCursor(Qt.PointingHandCursor)
        button_layout.addStretch(1)
        button_layout.addWidget(ok_btn)
        button_layout.addStretch(1)

        layout.addLayout(button_layout)
        dialog.exec()

    def _handle_job_choice(self, dialog: QDialog, button: QPushButton, button_type: str, item: QTreeWidgetItem, mode: str):
        """팝업 버튼 클릭 후 즉시 닫고 백그라운드 작업 예약"""
        dialog.accept()
        QTimer.singleShot(0, lambda: self._start_check_job(button, button_type, item, mode))

    def _apply_button_style(self, button: QPushButton, style_key: str = "default"):
        if not button:
            return
        style = self.BUTTON_STYLE_MAP.get(style_key, self.BLUE_BUTTON_STYLE)
        button.setStyleSheet(style)
        button.setProperty("is_yellow", style_key == "highlight")

    def _set_item_waiting(self, item: QTreeWidgetItem):
        """상태 컬럼을 애니메이션 아이콘으로 표시 (처리 중)"""
        if not item:
            return

        # 기존 텍스트는 빈 문자열로 (위젯이 표시됨)
        item.setText(5, "")

        # 애니메이션 아이콘 생성
        STATUS_COLUMN = 5
        gif_path = str(Path(__file__).resolve().parents[2] / "ui" / "lottie" / "red_arrows_left.gif")

        # 컨테이너 위젯 생성 (중앙 정렬용)
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)

        # 애니메이션 라벨 생성
        icon_label = QLabel()
        icon_label.setFixedSize(24, 24)

        movie = QMovie(gif_path)
        movie.setScaledSize(icon_label.size())
        icon_label.setMovie(movie)
        icon_label.setAttribute(Qt.WA_TranslucentBackground)
        icon_label.setStyleSheet("background: transparent;")

        layout.addWidget(icon_label)
        movie.start()

        # 트리에 위젯 설정
        self.tree.setItemWidget(item, STATUS_COLUMN, container)

        # 참조 유지 (가비지 컬렉션 방지)
        if not hasattr(self, '_waiting_animations'):
            self._waiting_animations = {}
        self._waiting_animations[id(item)] = (container, movie, icon_label)

        self._notify_check_changed()

    def _clear_item_waiting(self, item: QTreeWidgetItem):
        """아이템의 애니메이션 아이콘 제거"""
        if not item:
            return

        STATUS_COLUMN = 5

        # 위젯 제거
        self.tree.removeItemWidget(item, STATUS_COLUMN)

        # 참조 정리
        if hasattr(self, '_waiting_animations'):
            item_id = id(item)
            if item_id in self._waiting_animations:
                container, movie, icon_label = self._waiting_animations[item_id]
                movie.stop()
                del self._waiting_animations[item_id]

    def _fetch_button_column_value(self, button_type: str, item: QTreeWidgetItem) -> str:
        col_index = 6 if button_type == "X_PROXY" else 7
        value = item.text(col_index)
        return value.strip() if value else ""

    def _get_asset_code(self, item: QTreeWidgetItem) -> str:
        return item.data(1, Qt.UserRole) or item.text(1)

    def _get_scene_description(self, item: QTreeWidgetItem) -> str:
        """Item의 scene_description 값 추출 (컬럼 2번 UserRole에 저장됨)"""
        return item.data(2, Qt.UserRole) if item else "-"

    def _get_asset_type(self, item: QTreeWidgetItem) -> str:
        """Item의 asset_type 값 추출 (컬럼 3번: TYPE)"""
        return item.text(3) if item else "-"

    def _build_xproxy_path(self, scene_description: str, asset_type: str, target: str = "x_proxy") -> Optional[str]:
        """
        scene_description과 asset_type에서 X_Proxy 또는 X_Master 경로 생성

        Args:
            scene_description: ShotGrid scene_description (예: tp_c0082ma_e200_kite)
            asset_type: Asset type (예: cha, prop, env)
            target: "x_proxy" 또는 "x_master"

        Returns:
            X_Proxy/X_Master 파일 경로
            예: /show/TPM2/X_proxy/p46_tpmovie/master/ch/tp_c0082ma_e200_kite/tp_c0082ma_e200_kite_set.mb
        """
        if not scene_description or scene_description == "-":
            print(f"⚠ scene_description이 없습니다")
            return None

        # scene_description에서 type 추론 (가장 정확함)
        if scene_description.startswith("tp_b"):
            type_short = "bg"
        elif scene_description.startswith("tp_c"):
            type_short = "ch"
        elif scene_description.startswith("tp_p"):
            type_short = "pr"
        elif scene_description.startswith("mastercam"):
            type_short = "cam"
        else:
            # Asset type 매핑: cha → ch, prop → pr, env → bg
            type_mapping = {
                "cha": "ch",
                "prop": "pr",
                "env": "bg",
                "cam": "cam",
            }
            type_short = type_mapping.get(asset_type, asset_type)

        # Base path 결정
        if target == "x_proxy":
            base = "/show/TPM2/X_proxy/p46_tpmovie/master"
        elif target == "x_master":
            base = "/show/TPM2/X_master/p46_tpmovie/master"
        else:
            print(f"⚠ 알 수 없는 target: {target}")
            return None

        # 최종 경로 구성 - 실제 파일 확인
        # 먼저 model/ 디렉토리에서 파일 찾기
        model_dir = f"{base}/{type_short}/{scene_description}/model"
        main_dir = f"{base}/{type_short}/{scene_description}"
        
        # 가능한 파일명 목록 
        possible_files = [
            f"{model_dir}/{scene_description}.mb",  # model/tp_xxx.mb
            f"{main_dir}/{scene_description}_set.mb",  # tp_xxx_set.mb
            f"{main_dir}/{scene_description}.mb",  # tp_xxx.mb
        ]
        
        # 실제 존재하는 파일 찾기
        for file_path in possible_files:
            if os.path.exists(file_path):
                print(f"✓ Maya 파일 발견: {file_path}")
                return file_path
        
        # 파일을 찾지 못한 경우 기본 경로 반환
        print(f"⚠ Maya 파일을 찾을 수 없습니다. 시도한 경로들:")
        for file_path in possible_files:
            print(f"  - {file_path}")
        
        # 기본값으로 첫 번째 경로 반환
        return possible_files[0]

    def _show_checking_popup(self):
        """Local 작업 시작 시 checking 팝업 표시"""
        dialog = QDialog(self.tree)
        dialog.setWindowTitle("Checking")
        dialog.setFixedSize(400, 180)
        dialog.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        dialog.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(15, 23, 42, 0.95),
                            stop:1 rgba(15, 23, 42, 0.95));
                border: 2px solid rgba(59, 130, 246, 0.4);
                border-radius: 16px;
            }
            QLabel {
                color: #e2e8f0;
                font-size: 18px;
                font-weight: 600;
            }
            QPushButton {
                border: 1px solid rgba(148, 163, 184, 0.4);
                border-radius: 10px;
                padding: 10px 18px;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
                color: #f8fafc;
                background-color: rgba(37, 99, 235, 0.9);
            }
            QPushButton:hover {
                background-color: rgba(29, 78, 216, 0.9);
            }
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        message_label = QLabel("checking !!!")
        message_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(message_label)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(24)

        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(dialog.accept)
        ok_btn.setCursor(Qt.PointingHandCursor)
        ok_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        ok_btn.setMinimumWidth(70)
        ok_btn.setMaximumWidth(110)

        button_layout.addStretch(1)
        button_layout.addWidget(ok_btn)
        button_layout.addStretch(1)

        layout.addLayout(button_layout)

        dialog.exec()

    def _show_submit_popup(self):
        """Renderfarm 작업 시작 시 Submit 팝업 표시"""
        dialog = QDialog(self.tree)
        dialog.setWindowTitle("Submit")
        dialog.setFixedSize(400, 180)
        dialog.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        dialog.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(15, 23, 42, 0.95),
                            stop:1 rgba(15, 23, 42, 0.95));
                border: 2px solid rgba(139, 92, 246, 0.4);
                border-radius: 16px;
            }
            QLabel {
                color: #e2e8f0;
                font-size: 18px;
                font-weight: 600;
            }
            QPushButton {
                border: 1px solid rgba(148, 163, 184, 0.4);
                border-radius: 10px;
                padding: 10px 18px;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
                color: #f8fafc;
                background-color: rgba(139, 92, 246, 0.9);
            }
            QPushButton:hover {
                background-color: rgba(124, 58, 237, 0.9);
            }
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        message_label = QLabel("Submit !!")
        message_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(message_label)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(24)

        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(dialog.accept)
        ok_btn.setCursor(Qt.PointingHandCursor)
        ok_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        ok_btn.setMinimumWidth(70)
        ok_btn.setMaximumWidth(110)

        button_layout.addStretch(1)
        button_layout.addWidget(ok_btn)
        button_layout.addStretch(1)

        layout.addLayout(button_layout)

        dialog.exec()

    def _start_check_job(self, button: QPushButton, button_type: str, item: QTreeWidgetItem, mode: str):
        """팝업에서 Renderfarm/Local 선택 시 상태 설정과 백그라운드 실행"""
        # Local 모드일 때 checking 팝업 표시
        if mode == "local":
            self._show_checking_popup()
        # Renderfarm 모드일 때 Submit 팝업 표시
        elif mode == "renderfarm":
            self._show_submit_popup()

        self._reset_peer_button(button_type, item)
        self._set_item_waiting(item)
        
        # button이 None일 수 있으므로 체크
        if button:
            button.setProperty("pending_mode", mode)
            button.setProperty("pending_type", button_type)
        print(f"✓ {button_type} 작업({mode}) 시작: STATUS >>>로 설정됨")
        ftp_date_value = self._fetch_button_column_value(button_type, item)
        self._launch_check_process(item, button_type, mode, ftp_date_value)

    def _launch_check_process(self, item: QTreeWidgetItem, button_type: str, mode: str, ftp_date_value: str):
        """X_Proxy/X_Master 검사 처리 (xproxy_processor 연동)"""
        from src.services.xproxy_processor import process_xproxy_local, process_xproxy_renderfarm

        # scene_description과 asset_type, asset_code 추출
        scene_description = self._get_scene_description(item)
        asset_type = self._get_asset_type(item)
        asset_code = self._get_asset_code(item)

        # X_Proxy 경로 생성
        target = "x_proxy" if button_type == "X_PROXY" else "x_master"
        xproxy_path = self._build_xproxy_path(scene_description, asset_type, target)

        if not xproxy_path:
            print(f"✗ X_Proxy 경로 생성 실패: {scene_description} ({asset_type})")
            return

        print(f"✓ X_Proxy 경로: {xproxy_path}")

        try:
            # Mode에 따라 처리 분기
            if mode == "local":
                # 로컬 처리: 백업 + mayaStandaloneBatch 실행
                print(f"\n🖥️  로컬 처리 시작: {xproxy_path}")
                backup_path = convert_xproxy_to_backup(xproxy_path)
                if not backup_file(xproxy_path, backup_path):
                    print(f"✗ 로컬 처리 백업 실패: {xproxy_path}")
                else:
                    script_path = Path(__file__).resolve().parents[2] / "script" / "mayaStandaloneBatch.sh"
                    if not script_path.exists():
                        print(f"⚠ mayaStandaloneBatch.sh을 찾을 수 없습니다: {script_path}")
                    else:
                        args = [
                            str(script_path),
                            xproxy_path,
                            "win",
                            "TPM2",
                            self.tool_user,
                            ftp_date_value or ""
                        ]
                        try:
                            print("▶ mayaStandaloneBatch.sh 호출 명령어:")
                            print("  " + " ".join(args))
                            subprocess.Popen(args, env=os.environ.copy())
                            print("✓ 로컬 배치 스크립트 실행 시작")

                            # X_PROXY 콜백 호출 (ShotGrid 업데이트)
                            if button_type == "X_PROXY" and self.on_xproxy_job_started:
                                print(f"✓ X_PROXY 콜백 호출: on_xproxy_job_started({asset_code}, {ftp_date_value})")
                                self.on_xproxy_job_started(asset_code, ftp_date_value or "", scene_description, mode)

                        except Exception as exc:
                            print(f"✗ 로컬 스크립트 실행 실패: {exc}")

            elif mode == "renderfarm":
                # 렌더팜 처리: 백업 + Tractor 제출
                print(f"\n🚀 렌더팜 처리 시작: {xproxy_path}")
                job_id = process_xproxy_renderfarm(
                    xproxy_paths=[xproxy_path],
                    scan_mode="win",
                    priority=100,
                    date_ftp_map={xproxy_path: ftp_date_value} if ftp_date_value else None,
                    print_alf=False,  # Alf 스크립트 출력 안함
                    dry_run=False     # 실제 렌더팜 제출
                )
                if job_id:
                    if job_id == "DRY_RUN":
                        print(f"✓ 렌더팜 DRY RUN 완료: {xproxy_path}")
                        print("⚠  실제로 제출하려면 dry_run=False로 설정하세요.")
                    else:
                        print(f"✓ 렌더팜 제출 완료 (Job ID: {job_id}): {xproxy_path}")

                        # X_PROXY 콜백 호출 (ShotGrid 업데이트)
                        if button_type == "X_PROXY" and self.on_xproxy_job_started:
                            print(f"✓ X_PROXY 콜백 호출: on_xproxy_job_started({asset_code}, {ftp_date_value})")
                            self.on_xproxy_job_started(asset_code, ftp_date_value or "", scene_description, mode)
                else:
                    print(f"✗ 렌더팜 제출 실패: {xproxy_path}")

        except Exception as exc:
            print(f"✗ {button_type} {mode} 처리 중 오류: {exc}")
            import traceback
            traceback.print_exc()

    def _normalize_scene_name(self, scene_name: str) -> str:
        if not scene_name:
            return ""
        stem = Path(scene_name).stem
        if stem.endswith("_set"):
            stem = stem[:-4]
        return stem

    def _find_item_by_scene(self, scene_name: str) -> Optional[QTreeWidgetItem]:
        if not self.tree:
            return None
        target = self._normalize_scene_name(scene_name)

        # 1. _scene_lookup에서 검색
        if scene_name in self._scene_lookup:
            return self._scene_lookup[scene_name]
        if target in self._scene_lookup:
            return self._scene_lookup[target]

        # 2. item.text(1)으로 검색 (asset_code)
        for idx in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(idx)
            if item and self._normalize_scene_name(item.text(1)) == target:
                return item

        # 3. item.text(1) 또는 item.data(1, Qt.UserRole)로 검색 (asset_code)
        for idx in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(idx)
            if not item:
                continue
            if item.text(1) == scene_name:
                return item
            if item.data(1, Qt.UserRole) == scene_name:
                return item

        # 4. item.data(2, Qt.UserRole)로 검색 (scene_description)
        for idx in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(idx)
            if not item:
                continue
            scene_desc = item.data(2, Qt.UserRole)
            if scene_desc:
                if scene_desc == scene_name:
                    print(f"[DEBUG] -> Found by exact scene_description match: {scene_desc}")
                    return item
                if self._normalize_scene_name(scene_desc) == target:
                    print(f"[DEBUG] -> Found by normalized scene_description: {scene_desc} -> {target}")
                    return item

        return None

    def apply_job_notification(
        self,
        scene_name: str,
        location: str,
        ftp_date: str,
        status_override: Optional[str] = None,
        highlight_button: bool = True,
        column_update: bool = True
    ) -> Optional[str]:
        print(f"[DEBUG] apply_job_notification(scene='{scene_name}', normalized='{self._normalize_scene_name(scene_name)}', location='{location}', ftp_date='{ftp_date}', status_override='{status_override}')")
        item = self._find_item_by_scene(scene_name)
        if not item:
            print(f"[DEBUG] -> scene not found for '{scene_name}'")
            return None

        button_type = "X_PROXY" if "proxy" in location.lower() else "X_MASTER"
        status_text = status_override or button_type
        status_color = self.STATUS_COLORS.get(status_text)

        # 애니메이션 아이콘 제거 후 상태 텍스트 설정
        self._clear_item_waiting(item)
        item.setText(5, status_text)
        if status_color:
            item.setForeground(5, QBrush(QColor(status_color)))

        if column_update:
            column = 6 if button_type == "X_PROXY" else 7
            date_text = ftp_date if ftp_date else "-"
            
            # 디버그 로그
            print(f"[DEBUG] apply_job_notification column_update: column={column}, date_text='{date_text}'")
            
            # X_PROXY 컬럼 업데이트 시 기존 형식 유지
            if column == 6:  # X_PROXY
                # 초기 로딩과 동일한 방식으로 처리
                # 현재 위치가 X_proxy인지 확인 (ShotGrid의 current_location 기준)
                # 여기서는 단순히 날짜만 설정 (체크마크는 current_location 기준)
                item.setText(column, date_text)
                
                # 날짜가 있으면 녹색 배경
                if date_text != "-":
                    item.setBackground(column, QBrush(QColor("#00FF00")))  # 녹색 배경
                    item.setForeground(column, QBrush(QColor("#ffffff")))  # 흰색 텍스트
                else:
                    item.setBackground(column, QBrush(QColor("#0000FF")))  # 파란색 배경
                    item.setForeground(column, QBrush(QColor("#ffffff")))  # 흰색 텍스트
                
                print(f"[DEBUG] X_PROXY 컬럼 설정: text='{date_text}', bg=녹색" if date_text != "-" else f"[DEBUG] X_PROXY 컬럼 설정: text='{date_text}', bg=파란색")
            else:  # X_MASTER
                item.setText(column, date_text)

            if highlight_button:
                button = self.tree.itemWidget(item, column)
                if button:
                    self._apply_button_style(button, style_key="highlight")

        self._notify_check_changed()
        return self._get_asset_code(item)

    def refresh_asset_from_shotgrid(self, asset_code: str, shotgun_service):
        """
        ShotGrid에서 에셋 데이터를 다시 조회하여 tree item을 갱신합니다.

        Args:
            asset_code: Asset 코드
            shotgun_service: ShotgunService 인스턴스
        """
        if not self.tree or not asset_code:
            return

        print(f"[DEBUG] refresh_asset_from_shotgrid(asset_code='{asset_code}')")

        # ShotGrid에서 최신 데이터 조회
        asset_data = shotgun_service.get_asset_vtool_fields(asset_code)
        if not asset_data:
            print(f"[DEBUG] -> Asset {asset_code} 조회 실패")
            return

        print(f"[DEBUG] -> Asset {asset_code} 조회 성공")
        print(f"[DEBUG] -> VTool 필드: {asset_data}")

        # asset_code로 tree item 찾기
        item = None
        for idx in range(self.tree.topLevelItemCount()):
            temp_item = self.tree.topLevelItem(idx)
            if not temp_item:
                continue
            if temp_item.data(1, Qt.UserRole) == asset_code:
                item = temp_item
                break

        if not item:
            print(f"[DEBUG] -> Tree item not found for '{asset_code}'")
            return

        print(f"[DEBUG] -> Tree item found for '{asset_code}'")

        # VTool 필드로 UI 갱신
        vtool_status_list = asset_data.get('sg_vtool_status_list') or ""
        current_location = asset_data.get('sg_vtool_current_location') or ""
        current_working_date = asset_data.get('sg_vtool_current_working_date') or "-"
        current_working_proxy_date = asset_data.get('sg_vtool_current_working_proxy_date') or "-"

        # STATUS 컬럼 업데이트 (Column 5) - 애니메이션 아이콘 제거 후
        self._clear_item_waiting(item)
        status_text = vtool_status_list.upper() if vtool_status_list else "-"
        item.setText(5, status_text)
        status_color = self.STATUS_COLORS.get(status_text)
        if status_color:
            item.setForeground(5, QBrush(QColor(status_color)))

        # X_Proxy 날짜 업데이트 (Column 6) - 초기 로딩과 동일한 방식
        proxy_text = current_working_proxy_date if current_working_proxy_date else "-"
        location_lower = current_location.lower()
        is_x_proxy_location = location_lower == "x_proxy"
        
        if is_x_proxy_location and proxy_text != "-":
            item.setText(6, f"✓ {proxy_text}")
        else:
            item.setText(6, proxy_text)
            
        # 배경색 설정
        if proxy_text != "-":
            item.setBackground(6, QBrush(QColor("#00FF00")))  # 녹색 배경
        else:
            item.setBackground(6, QBrush(QColor("#0000FF")))  # 파란색 배경
        item.setForeground(6, QBrush(QColor("#ffffff")))  # 흰색 텍스트

        # X_Master 날짜 업데이트 (Column 7) - 초기 로딩과 동일한 방식
        master_text = current_working_date if current_working_date else "-"
        is_x_master_location = location_lower == "x_master"
        
        if is_x_master_location and master_text != "-":
            item.setText(7, f"✓ {master_text}")
        else:
            item.setText(7, master_text)
            
        # 배경색 설정
        if master_text != "-":
            item.setBackground(7, QBrush(QColor("#00FF00")))  # 녹색 배경
        else:
            item.setBackground(7, QBrush(QColor("#0000FF")))  # 파란색 배경
        item.setForeground(7, QBrush(QColor("#ffffff")))  # 흰색 텍스트

        # 버튼 스타일 업데이트 (current_location 기반)
        location_lower = current_location.lower()
        if location_lower == "x_proxy":
            button = self.tree.itemWidget(item, 6)
            if button:
                self._apply_button_style(button, style_key="highlight")
            peer_button = self.tree.itemWidget(item, 7)
            if peer_button:
                self._apply_button_style(peer_button, style_key="default")
        elif location_lower == "x_master":
            button = self.tree.itemWidget(item, 7)
            if button:
                self._apply_button_style(button, style_key="highlight")
            peer_button = self.tree.itemWidget(item, 6)
            if peer_button:
                self._apply_button_style(peer_button, style_key="default")

        print(f"[DEBUG] -> Tree item 갱신 완료: status={status_text}, location={current_location}, proxy_date={current_working_proxy_date}, master_date={current_working_date}")

        self._notify_check_changed()

    def _reset_peer_button(self, button_type: str, item: QTreeWidgetItem):
        peer_col = 7 if button_type == "X_PROXY" else 6
        peer_button = self.tree.itemWidget(item, peer_col)
        if peer_button:
            self._apply_button_style(peer_button, style_key="default")

    def populate(self, data: List[Tuple], is_history: bool = False):
        if not self.tree:
            return

        if is_history:
            self._setup_history_table()
            self.history_model.setData(data)
            self.tree.hide()
            self.history_table.show()
            print(f"✓ Populated {len(data)} items (virtualized table)")
            return

        if self.history_table:
            self.history_table.hide()
        self.tree.show()
        self.tree.setUpdatesEnabled(False)
        self.tree.clear()

        # 데이터 구조: (에셧코드, 실제이름, FTP_display, FTP 날짜, 상태, 마지막변환, 수정시간,
        #               Latest, JobID, 타입, vtool_status_list, vtool_ftp_latest_date,
        #               current_working_date, current_working_proxy_date, current_location,
        #               proxy_mtime, master_mtime, recent_history, scene_description, asset_id, rig_status, lookdev_status)
        # FTP_display는 이미 scene_description 값이 들어있음 (tab_data_manager.py에서 처리)
        for (
            asset_code,
            real_name,
            ftp_asset_display,
            ftp_date,
            status,
            last_convert,
            mtime,
            latest,
            job_id,
            asset_type,
            vtool_status_list,
            vtool_ftp_latest_date,
            current_working_date,
            current_working_proxy_date,
            current_location,
            proxy_mtime,
            master_mtime,
            recent_history,
            scene_description,
            asset_id,
            rig_status,
            lookdev_status,
        ) in data:
            item = QTreeWidgetItem(self.tree)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(0, Qt.Unchecked)  # 기본 해제 상태
            item.setText(1, real_name)           # FILE NAME (실제 에셋 이름)
            item.setData(1, Qt.UserRole, asset_code)
            item.setData(1, Qt.UserRole + 1, asset_id)  # ShotGrid Asset ID 저장
            item.setText(2, ftp_asset_display)   # FTP Asset
            item.setData(2, Qt.UserRole, scene_description)  # scene_description 저장
            item.setText(3, asset_type)          # TYPE
            item.setText(4, ftp_date)            # DATE

            # STATUS: ShotGrid sg_vtool_status_list 값을 그대로 사용
            # 값이 없을 때만 FTP 매칭 기반 status 사용
            location_value = (current_location or "").lower()
            is_x_proxy_location = location_value == "x_proxy"
            is_x_master_location = location_value == "x_master"

            if vtool_status_list and vtool_status_list not in ("-", "", None):
                # ShotGrid sg_vtool_status_list 값 그대로 사용
                display_status = vtool_status_list
            else:
                # ShotGrid 값이 없으면 FTP 매칭 기반 status 사용
                display_status = status

            # STATUS 컬럼: "new" 상태는 특별 스타일 (대문자 + 노란 배경 + 검정 글자)
            if display_status == "new":
                item.setText(5, "")  # 텍스트 비우기
                status_label = QLabel("NEW")
                status_label.setAlignment(Qt.AlignCenter)
                status_label.setStyleSheet("""
                    QLabel {
                        background-color: #fbbf24;
                        color: #1e293b;
                        font-weight: bold;
                        font-size: 11px;
                        padding: 4px 8px;
                        border-radius: 4px;
                    }
                """)
                self.tree.setItemWidget(item, 5, status_label)
            else:
                item.setText(5, display_status)
                status_color = self.STATUS_COLORS.get(display_status, "#9ca3af")
                item.setForeground(5, QBrush(QColor(status_color)))

            # X_PROXY 컬럼 (인덱스 6): 컬럼 기반 표시
            proxy_label = current_working_proxy_date or "-"
            proxy_display = proxy_label.strip()
            proxy_text = proxy_display if proxy_display else "-"

            # current_location이 X_proxy면 녹색 배경 + 체크마크로 하이라이트
            if is_x_proxy_location:
                item.setText(6, f"✓ {proxy_text}")
                item.setBackground(6, QBrush(QColor("#00FF00")))  # 녹색 마커 (delegate에서 진한 녹색으로 표시)
                item.setForeground(6, QBrush(QColor("#ffffff")))  # 흰색 텍스트
            elif proxy_text != "-":
                # X_proxy에 날짜가 있지만 현재 위치가 X_proxy가 아닌 경우
                item.setText(6, proxy_text)
                item.setBackground(6, QBrush(QColor("#00FF00")))  # 녹색 배경
                item.setForeground(6, QBrush(QColor("#ffffff")))  # 흰색 텍스트
            else:
                # 날짜가 없는 경우
                item.setText(6, proxy_text)
                item.setBackground(6, QBrush(QColor("#0000FF")))  # 파란색 마커 (delegate에서 파란색으로 표시)
                item.setForeground(6, QBrush(QColor("#ffffff")))  # 흰색 텍스트

            # X_MASTER 컬럼 (인덱스 7): 컬럼 기반 표시
            master_label = current_working_date or ""
            master_display = master_label.strip()
            master_text = master_display if master_display else "-"

            # current_location이 X_master면 녹색 배경 + 체크마크로 하이라이트
            if is_x_master_location:
                item.setText(7, f"✓ {master_text}")
                item.setBackground(7, QBrush(QColor("#00FF00")))  # 녹색 마커 (delegate에서 진한 녹색으로 표시)
                item.setForeground(7, QBrush(QColor("#ffffff")))  # 흰색 텍스트
            else:
                item.setText(7, master_text)
                item.setBackground(7, QBrush(QColor("#0000FF")))  # 파란색 마커 (delegate에서 파란색으로 표시)
                item.setForeground(7, QBrush(QColor("#ffffff")))  # 흰색 텍스트

            if scene_description and scene_description != "-":
                normalized_scene_desc = self._normalize_scene_name(scene_description)
                self._scene_lookup[scene_description] = item
                self._scene_lookup[normalized_scene_desc] = item
            self._scene_lookup[item.text(1)] = item

            # Progress 컬럼: 첫 번째 줄만 표시 (전체 내용은 클릭 시 팝업으로 표시)
            first_line = recent_history.split('\n')[0] if recent_history else "-"
            item.setText(8, first_line)      # IN PROGRESS (recent history - first line only)
            item.setText(9, rig_status or "-")   # RIG task status (인덱스 9)
            item.setText(10, lookdev_status or "-")  # LOOKDEV (인덱스 10)
            item.setText(11, "✓" if latest else "✗")  # LATEST (인덱스 11 - 제일 끝)

            # RIG 컬럼 색상 설정 (인덱스 9)
            rig_colors = {
                "final": "#10b981",  # 녹색 (완료)
                "wip": "#f59e0b",    # 주황 (진행중)
                "wait": "#6b7280",   # 회색 (대기)
                "clsd": "#3b82f6",   # 파랑 (종료)
                "hld": "#ef4444",    # 빨강 (홀드)
            }
            rig_color = rig_colors.get(rig_status, "#9ca3af")
            item.setForeground(9, QBrush(QColor(rig_color)))

            # LOOKDEV 컬럼 색상 설정 (인덱스 10)
            lookdev_color = rig_colors.get(lookdev_status, "#9ca3af")
            item.setForeground(10, QBrush(QColor(lookdev_color)))

            # LATEST 컬럼 색상 설정 (인덱스 11)
            latest_color = "#10b981" if latest else "#ef4444"
            item.setForeground(11, QBrush(QColor(latest_color)))

        self.tree.setUpdatesEnabled(True)

        # 데이터 로드 후 FILE NAME 컬럼으로 정렬 (컬럼 1번)
        self.tree.sortByColumn(1, Qt.AscendingOrder)

        print(f"✓ Populated {len(data)} items (tree widget)")

    def apply_filter(self, filter_type: str):
        self.current_filter = filter_type
        data = self.task_repository.get_filtered_tasks(self.tab_index, filter_type)

        # 전체 필터일 때 헤더를 "ASSETS"로 변경하고 데이터 그룹화
        if filter_type == "all":
            self._switch_to_asset_view()
            grouped_data = self._group_by_asset(data)
            self.populate_asset_view(grouped_data)
        else:
            self._switch_to_file_view()
            self.populate(data)

        filter_names = {
            "all": "전체",
            "pending": "신규 (NEW)",
            "processing": "복사중 (X_PROXY)",
            "completed": "완료 (X_MASTER)",
            "failed": "기타 (>>>)",
            "history": "History (X_MASTER+>>>)",
        }

        tab_names = ["Tractor", "Folder Copy", "Server Copy"]
        tab_name = tab_names[self.tab_index] if self.tab_index < len(tab_names) else f"Tab{self.tab_index + 1}"
        filter_name = filter_names.get(filter_type, filter_type)
        print(f"  ✓ {tab_name}: {filter_name} - {len(data)} items")
        return len(data)

    def _switch_to_asset_view(self):
        """전체 필터: FILE NAME → ASSETS (shotgun) 헤더로 변경"""
        if not self.tree:
            return
        header_item = self.tree.headerItem()
        if header_item:
            header_item.setText(1, "ASSETS (shotgun)")
            # TYPE 컬럼(2번)은 UI에 이미 정의됨

    def _switch_to_file_view(self):
        """다른 필터: ASSETS → FILE NAME 헤더로 변경"""
        if not self.tree:
            return
        header_item = self.tree.headerItem()
        if header_item:
            header_item.setText(1, "FILE NAME")
            header_item.setText(3, "FTP dir")
            # TYPE 컬럼(2번)은 그대로 유지

    def _group_by_asset(self, data: List[Tuple]) -> dict:
        """Asset 이름별로 데이터 그룹화"""
        grouped = {}
        for item in data:
            if len(item) < 10:
                continue

            asset_code = item[0]
            if asset_code not in grouped:
                grouped[asset_code] = []
            grouped[asset_code].append(item)
        return grouped

    def _aggregate_asset_status(self, statuses: List[str]) -> str:
        """scene_description/FTP 기반 상태 요약"""
        if not statuses:
            return "None"

        if all(status == "None" for status in statuses):
            return "None"

        if any(status == "wait" for status in statuses):
            return "wait"

        if any(status == "new" for status in statuses):
            return "new"

        return statuses[-1]

    def populate_asset_view(self, grouped_data: dict):
        """Asset 그룹별로 평면 리스트로 표시 (각 Asset당 1개 항목만)"""
        if not self.tree:
            return

        if self.history_table:
            self.history_table.hide()
        self.tree.show()
        self.tree.setUpdatesEnabled(False)
        self.tree.clear()

        total_assets = 0
        # 데이터 구조: (에셋코드, 실제이름, FTP_display, FTP 날짜, 상태, 마지막변환, 수정시간, Latest, JobID, 타입,
        #               vtool_status_list, vtool_ftp_latest_date, current_working_date,
        #               current_working_proxy_date, current_location, proxy_mtime, master_mtime,
        #               recent_history, scene_description)
        for asset_code, items in sorted(grouped_data.items()):
            # Asset 1개당 1개 항목만 생성 (부모-자식 구조 없음)
            item = QTreeWidgetItem(self.tree)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(0, Qt.Unchecked)  # 기본 해제 상태

            first_file = items[0]
            (
                asset_code_val,
                real_name,
                ftp_asset_display,
                ftp_date,
                _status,
                _last_convert,
                _mtime,
                _latest,
                _job_id,
                asset_type,
                _vtool_status_list,
                _vtool_ftp_latest_date,
                current_working_date,
                current_working_proxy_date,
                _current_location,
                _proxy_mtime,
                _master_mtime,
                recent_history,
                scene_desc,
                asset_id,
                rig_status,
                lookdev_status,
            ) = first_file
            # 인덱스 4: 상태
            # 인덱스 5: last_convert
            # 인덱스 6: mtime
            # 인덱스 7: latest
            # 인덱스 8: job_id
            # Asset 코드 표시 (ShotGrid code)
            item.setText(1, asset_code_val)
            item.setData(1, Qt.UserRole, asset_code_val)  # refresh_asset_from_shotgrid()에서 찾을 수 있도록

            # Asset Type 표시 (ShotGrid sg_asset_type)
            item.setText(2, ftp_asset_display)
            item.setData(2, Qt.UserRole, scene_desc)  # scene_description 저장
            item.setText(3, asset_type)

            # FTP 날짜
            item.setText(4, ftp_date)

            # STATUS: ShotGrid sg_vtool_status_list 값을 그대로 사용
            # 값이 없을 때만 FTP 매칭 기반 status 사용
            statuses = [file_item[4] for file_item in items]
            ftp_based_status = self._aggregate_asset_status(statuses)

            location_value = (_current_location or "").lower()
            is_x_proxy_loc = location_value == "x_proxy"
            is_x_master_loc = location_value == "x_master"

            if _vtool_status_list and _vtool_status_list not in ("-", "", None):
                # ShotGrid sg_vtool_status_list 값 그대로 사용
                display_status = _vtool_status_list
            else:
                # ShotGrid 값이 없으면 FTP 매칭 기반 status 사용
                display_status = ftp_based_status

            # STATUS 컬럼: "new" 상태는 특별 스타일 (대문자 + 노란 배경 + 검정 글자)
            item.setIcon(5, QIcon())
            if display_status == "new":
                item.setText(5, "")  # 텍스트 비우기
                status_label = QLabel("NEW")
                status_label.setAlignment(Qt.AlignCenter)
                status_label.setStyleSheet("""
                    QLabel {
                        background-color: #fbbf24;
                        color: #1e293b;
                        font-weight: bold;
                        font-size: 11px;
                        padding: 4px 8px;
                        border-radius: 4px;
                    }
                """)
                self.tree.setItemWidget(item, 5, status_label)
            else:
                item.setText(5, display_status)
                color = self.STATUS_COLORS.get(display_status)
                if color:
                    item.setForeground(5, QBrush(QColor(color)))

            # X_PROXY 컬럼 (인덱스 6): 컬럼 기반 표시
            proxy_label = current_working_proxy_date or "-"
            proxy_display = proxy_label.strip()
            proxy_text = proxy_display if proxy_display else "-"

            # current_location이 X_proxy면 녹색 배경 + 체크마크로 하이라이트
            if is_x_proxy_loc:
                item.setText(6, f"✓ {proxy_text}")
                item.setBackground(6, QBrush(QColor("#00FF00")))  # 녹색 마커 (delegate에서 진한 녹색으로 표시)
                item.setForeground(6, QBrush(QColor("#ffffff")))  # 흰색 텍스트
            elif proxy_text != "-":
                # X_proxy에 날짜가 있지만 현재 위치가 X_proxy가 아닌 경우
                item.setText(6, proxy_text)
                item.setBackground(6, QBrush(QColor("#00FF00")))  # 녹색 배경
                item.setForeground(6, QBrush(QColor("#ffffff")))  # 흰색 텍스트
            else:
                # 날짜가 없는 경우
                item.setText(6, proxy_text)
                item.setBackground(6, QBrush(QColor("#0000FF")))  # 파란색 마커 (delegate에서 파란색으로 표시)
                item.setForeground(6, QBrush(QColor("#ffffff")))  # 흰색 텍스트

            # X_MASTER 컬럼 (인덱스 7): 컬럼 기반 표시
            master_label = current_working_date or ""
            master_display = master_label.strip()
            master_text = master_display if master_display else "-"

            # current_location이 X_master면 녹색 배경 + 체크마크로 하이라이트
            if is_x_master_loc:
                item.setText(7, f"✓ {master_text}")
                item.setBackground(7, QBrush(QColor("#00FF00")))  # 녹색 마커 (delegate에서 진한 녹색으로 표시)
                item.setForeground(7, QBrush(QColor("#ffffff")))  # 흰색 텍스트
            else:
                item.setText(7, master_text)
                item.setBackground(7, QBrush(QColor("#0000FF")))  # 파란색 마커 (delegate에서 파란색으로 표시)
                item.setForeground(7, QBrush(QColor("#ffffff")))  # 흰색 텍스트

            # Progress 컬럼: 첫 번째 줄만 표시
            first_line = recent_history.split('\n')[0] if recent_history else "-"
            item.setText(8, first_line)

            # RIG 컬럼 (인덱스 9): Rig task status
            item.setText(9, rig_status or "-")
            # RIG 상태별 색상
            rig_colors = {
                "final": "#10b981",  # 녹색 (완료)
                "wip": "#f59e0b",    # 주황 (진행중)
                "wait": "#6b7280",   # 회색 (대기)
                "clsd": "#3b82f6",   # 파랑 (종료)
                "hld": "#ef4444",    # 빨강 (홀드)
            }
            rig_color = rig_colors.get(rig_status, "#94a3b8")
            item.setForeground(9, QBrush(QColor(rig_color)))

            # LOOKDEV 컬럼 (인덱스 10): Lookdev task status
            item.setText(10, lookdev_status or "-")
            lookdev_color = rig_colors.get(lookdev_status, "#94a3b8")  # 동일한 색상 스키마 사용
            item.setForeground(10, QBrush(QColor(lookdev_color)))

            # Latest 상태 (인덱스 11 - 제일 끝)
            all_latest = all(file_item[7] for file_item in items)  # latest는 데이터 인덱스 7
            item.setText(11, "✓" if all_latest else "✗")
            latest_color = "#10b981" if all_latest else "#ef4444"
            item.setForeground(11, QBrush(QColor(latest_color)))

            # Asset ID 저장 (ShotGrid 페이지 링크용)
            if asset_id:
                item.setData(1, Qt.UserRole + 1, asset_id)

            # _scene_lookup에 추가 (실시간 업데이트용)
            if scene_desc and scene_desc not in ("-", "", None):
                normalized_scene_desc = self._normalize_scene_name(scene_desc)
                self._scene_lookup[scene_desc] = item
                self._scene_lookup[normalized_scene_desc] = item
            self._scene_lookup[asset_code_val] = item

            total_assets += 1

        self.tree.setUpdatesEnabled(True)
        print(f"✓ Populated {total_assets} assets (flat asset view)")

    def update_asset_status_by_scene_desc(self, scene_description: str, new_status: str, ftp_date: str = None) -> bool:
        """
        scene_description으로 에셋을 찾아 status와 date 컬럼을 업데이트

        Args:
            scene_description: 에셋의 scene_description (예: tp_c0078ma_e200_romi_daily)
            new_status: 새로운 상태 값 (예: "new", "wait", "None")
            ftp_date: FTP 날짜 (예: "251127") - 선택적

        Returns:
            bool: 업데이트 성공 여부
        """
        # _scene_lookup에서 item 찾기
        item = self._scene_lookup.get(scene_description)

        if not item:
            # normalized 버전으로도 시도
            normalized = self._normalize_scene_name(scene_description)
            item = self._scene_lookup.get(normalized)

        if not item:
            print(f"⚠ status 업데이트 실패: {scene_description} 항목을 찾을 수 없음")
            return False

        # STATUS 컬럼 (인덱스 5) 업데이트
        # "new" 상태는 특별 스타일: 대문자 + 노란 배경 + 검정 글자 (QLabel 사용)
        if new_status == "new":
            item.setText(5, "")  # 텍스트 비우기
            status_label = QLabel("NEW")
            status_label.setAlignment(Qt.AlignCenter)
            status_label.setStyleSheet("""
                QLabel {
                    background-color: #fbbf24;
                    color: #1e293b;
                    font-weight: bold;
                    font-size: 11px;
                    padding: 4px 8px;
                    border-radius: 4px;
                }
            """)
            self.tree.setItemWidget(item, 5, status_label)
        else:
            # 기존 위젯(QLabel, 애니메이션 등) 제거
            self._clear_item_waiting(item)
            self.tree.removeItemWidget(item, 5)
            status_color = self.STATUS_COLORS.get(new_status, "#9ca3af")
            item.setText(5, new_status)
            item.setForeground(5, QBrush(QColor(status_color)))

        # DATE 컬럼 (인덱스 4) 업데이트 - ftp_date가 있으면
        if ftp_date:
            item.setText(4, ftp_date)
            item.setForeground(4, QBrush(QColor("#10b981")))  # 녹색

        # "new" 상태면 X_PROXY(6), X_MASTER(7) 컬럼 스타일 리셋 (배경색 제거)
        if new_status == "new":
            # X_PROXY 컬럼 리셋 (기본 스타일 - 배경 투명)
            item.setBackground(6, QBrush(QColor(0, 0, 0, 0)))  # 투명 배경
            item.setForeground(6, QBrush(QColor("#93c5fd")))
            # 체크마크 제거
            current_proxy_text = item.text(6)
            if current_proxy_text.startswith("✓ "):
                item.setText(6, current_proxy_text[2:])

            # X_MASTER 컬럼 리셋 (기본 스타일 - 배경 투명)
            item.setBackground(7, QBrush(QColor(0, 0, 0, 0)))  # 투명 배경
            item.setForeground(7, QBrush(QColor("#93c5fd")))
            # 체크마크 제거
            current_master_text = item.text(7)
            if current_master_text.startswith("✓ "):
                item.setText(7, current_master_text[2:])

        print(f"✓ UI 업데이트: {scene_description} → status={new_status}, date={ftp_date or '(유지)'}")
        return True
