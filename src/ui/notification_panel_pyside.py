#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PySide6 기반 알림 패널 UI - UI 파일 기반
종 아이콘 클릭 시 표시되는 팝업 패널
"""

from pathlib import Path
from PySide6.QtCore import Qt, QFile, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QFrame, QLabel, QSizePolicy
from PySide6.QtUiTools import QUiLoader
from PySide6.QtGui import QFont


class NotificationItem(QFrame):
    """UI 파일 기반 알림 아이템"""

    def __init__(self, notification: dict, notification_manager, parent=None):
        super().__init__(parent)
        self.notification = notification
        self.notification_manager = notification_manager
        self._load_ui()
        self._create_unread_badge()
        self._populate_data()

        # 메시지 길이에 따라 높이 동적 조절
        message = self.notification.get('message', '')
        line_count = message.count('\n') + 1
        # 글자 수 기반 줄 수 추가 (약 40자당 1줄)
        char_lines = len(message) // 40
        total_lines = max(line_count, char_lines + 1)

        base_height = 70  # 기본 높이 (제목 + 시간)
        line_height = 18  # 줄당 높이
        calculated_height = base_height + (total_lines * line_height)
        item_height = max(90, min(calculated_height, 200))  # 최소 90, 최대 200

        self.setMinimumHeight(item_height)
        self.setMaximumHeight(item_height)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        # 클릭 이벤트 활성화
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)

    def _create_unread_badge(self):
        """읽지 않은 알림 오른쪽 하단 내부에 작은 점 표시"""
        self._unread_badge = QLabel(self)
        self._unread_badge.setFixedSize(12, 12)
        self._unread_badge.setStyleSheet("""
            QLabel {
                background-color: #fbbf24;
                border-radius: 6px;
                border: 2px solid rgba(15, 23, 42, 0.9);
            }
        """)
        self._unread_badge.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._unread_badge.hide()
        self._position_unread_badge()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_unread_badge()

    def _position_unread_badge(self):
        if not hasattr(self, "_unread_badge"):
            return
        margin = 4
        offset_from_right = 18
        offset_from_bottom = 12
        x = self.width() - self._unread_badge.width() - offset_from_right
        y = self.height() - self._unread_badge.height() - margin - offset_from_bottom
        self._unread_badge.move(max(margin, x), max(margin, y))

    def mousePressEvent(self, event):
        """알림 클릭 시 읽음 처리"""
        if not self.notification.get('read', False):
            # 읽음 상태로 변경
            notif_id = self.notification.get('id')
            self.notification_manager.mark_as_read(notif_id)

            # UI 업데이트
            self.notification['read'] = True
            self._populate_data()

        super().mousePressEvent(event)

    def _load_ui(self):
        """UI 파일 로드"""
        project_root = Path(__file__).resolve().parents[2]  # MayaDataConverter/
        ui_file_path = project_root / "ui" / "notification_item.ui"

        ui_file = QFile(str(ui_file_path))
        if not ui_file.open(QFile.ReadOnly):
            print(f"⚠ Cannot open UI file: {ui_file_path}")
            return

        loader = QUiLoader()
        ui_widget = loader.load(ui_file, None)
        ui_file.close()

        if not ui_widget:
            print("⚠ Failed to load NotificationItem UI")
            return

        # UI 위젯을 현재 프레임에 추가
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(ui_widget)

        # UI 요소 참조 저장
        self.ui = ui_widget

    def _populate_data(self):
        """알림 데이터 채우기"""
        if not hasattr(self, 'ui'):
            return

        # 제목, 메시지, 시간 설정
        title_label = self.ui.findChild(QWidget, "titleLabel")
        if title_label:
            title_label.setText(self.notification.get('title', '알림'))

        message_label = self.ui.findChild(QWidget, "messageLabel")
        if message_label:
            message_label.setText(self.notification.get('message', ''))

        time_label = self.ui.findChild(QWidget, "timeLabel")
        if time_label:
            time_label.setText(self.notification.get('timestamp', ''))

        # 읽음/읽지 않음 상태 반영
        is_read = self.notification.get('read', False)
        if is_read:
            # 읽은 알림: 투명도 낮추고 색상 변경
            self.ui.setStyleSheet("""
                QFrame {
                    background-color: rgba(30, 41, 59, 0.15);
                    border: none;
                    border-radius: 8px;
                    padding: 0px;
                    margin: 4px 0;
                }
                QFrame:hover {
                    background-color: rgba(30, 41, 59, 0.25);
                }
            """)
            if title_label:
                title_label.setStyleSheet("font-weight: normal; font-size: 13px; color: #94a3b8; padding: 0px;")
            if message_label:
                message_label.setStyleSheet("color: #64748b; font-size: 12px; padding: 0px;")
            if hasattr(self, "_unread_badge"):
                self._unread_badge.hide()
        else:
            # 읽지 않은 알림: 기본 스타일 유지 + 파란색 점 표시
            self.ui.setStyleSheet("""
                QFrame {
                    background-color: rgba(30, 41, 59, 0.3);
                    border-left: 3px solid #3b82f6;
                    border-radius: 8px;
                    padding: 0px;
                    margin: 4px 0;
                }
                QFrame:hover {
                    background-color: rgba(30, 41, 59, 0.5);
                }
            """)
            if hasattr(self, "_unread_badge"):
                self._unread_badge.show()
            if title_label:
                title_label.setStyleSheet("font-weight: bold; font-size: 13px; color: #f1f5f9; padding: 0px; border: none;")
            if message_label:
                message_label.setStyleSheet("color: #cbd5e1; font-size: 12px; padding: 0px; border: none;")


class NotificationPanel(QWidget):
    """UI 파일 기반 알림 패널"""

    # 패널 닫힐 때 emit되는 시그널
    panel_closed = Signal()

    def __init__(self, notification_manager, parent=None):
        super().__init__(parent)
        self.notification_manager = notification_manager
        self.parent_widget = parent
        self._load_ui()
        self.load_notifications()

        # 팝업 윈도우 플래그 설정 (부모 없이 독립 윈도우)
        self.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)

    def closeEvent(self, event):
        """패널 닫힐 때 시그널 emit"""
        self.panel_closed.emit()
        super().closeEvent(event)

    def hideEvent(self, event):
        """패널 숨겨질 때 시그널 emit"""
        self.panel_closed.emit()
        super().hideEvent(event)

    def _load_ui(self):
        """UI 파일 로드"""
        project_root = Path(__file__).resolve().parents[2]  # MayaDataConverter/
        ui_file_path = project_root / "ui" / "notification_panel.ui"

        ui_file = QFile(str(ui_file_path))
        if not ui_file.open(QFile.ReadOnly):
            print(f"⚠ Cannot open UI file: {ui_file_path}")
            return

        loader = QUiLoader()
        ui_widget = loader.load(ui_file, None)
        ui_file.close()

        if not ui_widget:
            print("⚠ Failed to load NotificationPanel UI")
            return

        # UI 위젯을 현재 윈도우에 추가
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(ui_widget)

        # UI 파일의 크기를 그대로 사용
        self.setFixedSize(ui_widget.size())

        # UI 요소 참조 저장
        self.ui = ui_widget

        # scrollAreaWidgetContents 위젯 찾기
        scroll_widget = self.ui.findChild(QWidget, "scrollAreaWidgetContents")
        self.notifications_layout = scroll_widget.layout() if scroll_widget else None

        # 버튼 연결
        # 모두 읽음 버튼
        mark_all_btn = self.ui.findChild(QWidget, "markAllReadButton")
        if mark_all_btn:
            mark_all_btn.clicked.connect(self.mark_all_as_read)

        # 모두 삭제 버튼
        delete_all_btn = self.ui.findChild(QWidget, "deleteAllButton")
        if delete_all_btn:
            delete_all_btn.clicked.connect(self.delete_all_notifications)

        # 닫기 버튼
        close_btn = self.ui.findChild(QWidget, "closeButton")
        if close_btn:
            close_btn.clicked.connect(self.close)

    def load_notifications(self):
        """알림 로드"""
        if not hasattr(self, 'notifications_layout') or not self.notifications_layout:
            return

        # 기존 알림 삭제
        while self.notifications_layout.count() > 0:
            item = self.notifications_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        notifications = self.notification_manager.get_all_notifications()

        if not notifications:
            # Empty state
            empty_label = QLabel("알림이 없습니다")
            empty_label.setAlignment(Qt.AlignCenter)
            empty_label.setStyleSheet("color: #64748b; font-size: 14pt; padding: 40px;")
            self.notifications_layout.addWidget(empty_label)
            self.notifications_layout.addStretch()  # 빈 공간 채우기
        else:
            # 알림 추가
            for notification in notifications:
                notif_item = NotificationItem(notification, self.notification_manager)
                self.notifications_layout.addWidget(notif_item)
            # 마지막에 stretch 추가 - 알림들을 위쪽에 고정
            self.notifications_layout.addStretch()

    def mark_all_as_read(self):
        """모든 알림 읽음 처리"""
        self.notification_manager.mark_all_as_read()
        self.load_notifications()

    def delete_all_notifications(self):
        """모든 알림 삭제"""
        self.notification_manager.clear_all()
        self.load_notifications()

    def add_notification(self, title: str, message: str, notification_type: str = "info"):
        """새 알림 추가"""
        self.notification_manager.add_notification(title, message, notification_type)
        self.load_notifications()

    def show_at_button(self, button):
        """버튼 근처에 팝업 표시 (오른쪽 상단)"""
        if not button:
            self.show()
            return

        # 버튼의 전역 좌표 가져오기
        button_pos = button.mapToGlobal(button.rect().bottomRight())

        # 패널을 버튼 오른쪽 아래에 배치
        panel_x = button_pos.x() - self.width() + 20  # 버튼 오른쪽 정렬
        panel_y = button_pos.y() + 5  # 버튼 아래 약간 간격

        self.move(panel_x, panel_y)
        self.show()
        self.raise_()
        self.activateWindow()
