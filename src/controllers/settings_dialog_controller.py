#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
설정 다이얼로그 컨트롤러
Google Chat 웹훅 등 앱 설정을 관리하는 다이얼로그
"""

from pathlib import Path
import threading

from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QCheckBox,
    QLineEdit,
    QPushButton,
    QWidget,
    QMessageBox,
)

from src.services.settings_manager import get_settings_manager
from src.services.google_chat_service import get_google_chat_service


class TestWorkerSignals(QObject):
    """테스트 스레드 시그널"""
    finished = Signal(bool)  # 성공 여부


class SettingsDialog(QDialog):
    """설정 다이얼로그"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = get_settings_manager()
        self.google_chat = get_google_chat_service()

        self._setup_ui()
        self._load_settings()
        self._connect_signals()

    def _setup_ui(self):
        """UI 구성"""
        self.setWindowTitle("설정")
        self.setFixedSize(550, 320)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)

        # 다크 테마 스타일
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(15, 23, 42, 0.98),
                            stop:1 rgba(30, 41, 59, 0.98));
                border: 2px solid rgba(59, 130, 246, 0.4);
                border-radius: 16px;
            }
            QLabel {
                color: #e2e8f0;
                font-size: 13px;
            }
            QLabel#titleLabel {
                color: #f1f5f9;
                font-size: 18px;
                font-weight: bold;
            }
            QLabel#descLabel {
                color: #94a3b8;
                font-size: 11px;
            }
            QCheckBox {
                color: #e2e8f0;
                font-size: 13px;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid rgba(148, 163, 184, 0.5);
                background-color: rgba(30, 41, 59, 0.8);
            }
            QCheckBox::indicator:checked {
                background-color: rgba(59, 130, 246, 0.9);
                border-color: rgba(59, 130, 246, 0.9);
            }
            QLineEdit {
                background-color: rgba(30, 41, 59, 0.8);
                border: 1px solid rgba(71, 85, 105, 0.5);
                border-radius: 8px;
                padding: 10px 12px;
                color: #e2e8f0;
                font-size: 12px;
            }
            QLineEdit:focus {
                border-color: rgba(59, 130, 246, 0.7);
            }
            QLineEdit:disabled {
                background-color: rgba(30, 41, 59, 0.4);
                color: #64748b;
            }
            QPushButton {
                border: 1px solid rgba(148, 163, 184, 0.4);
                border-radius: 8px;
                padding: 10px 20px;
                font-size: 13px;
                font-weight: bold;
                min-width: 80px;
                color: #f8fafc;
            }
            QPushButton#saveButton {
                background-color: rgba(59, 130, 246, 0.9);
            }
            QPushButton#saveButton:hover {
                background-color: rgba(37, 99, 235, 0.9);
            }
            QPushButton#cancelButton {
                background-color: rgba(75, 85, 99, 0.8);
            }
            QPushButton#cancelButton:hover {
                background-color: rgba(107, 114, 128, 0.8);
            }
            QPushButton#testButton {
                background-color: rgba(16, 185, 129, 0.9);
                min-width: 60px;
            }
            QPushButton#testButton:hover {
                background-color: rgba(5, 150, 105, 0.9);
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # 제목
        title_label = QLabel("알림 설정")
        title_label.setObjectName("titleLabel")
        layout.addWidget(title_label)

        # 쉐이킹 체크박스
        self.shake_checkbox = QCheckBox("알림 시 윈도우 흔들림 효과")
        layout.addWidget(self.shake_checkbox)

        layout.addSpacing(8)

        # Google Chat 체크박스
        self.google_chat_checkbox = QCheckBox("Google Chat 알림 활성화")
        layout.addWidget(self.google_chat_checkbox)

        # 웹훅 URL 라벨
        webhook_label = QLabel("Google Chat Webhook URL")
        layout.addWidget(webhook_label)

        # 웹훅 URL 입력 + 테스트 버튼
        url_layout = QHBoxLayout()
        url_layout.setSpacing(8)

        self.webhook_input = QLineEdit()
        self.webhook_input.setPlaceholderText("https://chat.googleapis.com/v1/spaces/...")
        url_layout.addWidget(self.webhook_input)

        self.test_button = QPushButton("테스트")
        self.test_button.setObjectName("testButton")
        self.test_button.setCursor(Qt.PointingHandCursor)
        url_layout.addWidget(self.test_button)

        layout.addLayout(url_layout)

        # 설명
        desc_label = QLabel("작업 완료 시 Google Chat으로 알림이 전송됩니다.")
        desc_label.setObjectName("descLabel")
        layout.addWidget(desc_label)

        layout.addStretch(1)

        # 버튼 레이아웃
        button_layout = QHBoxLayout()
        button_layout.addStretch(1)

        self.cancel_button = QPushButton("취소")
        self.cancel_button.setObjectName("cancelButton")
        self.cancel_button.setCursor(Qt.PointingHandCursor)
        button_layout.addWidget(self.cancel_button)

        self.save_button = QPushButton("저장")
        self.save_button.setObjectName("saveButton")
        self.save_button.setCursor(Qt.PointingHandCursor)
        button_layout.addWidget(self.save_button)

        layout.addLayout(button_layout)

    def _connect_signals(self):
        """시그널 연결"""
        self.google_chat_checkbox.toggled.connect(self._on_checkbox_toggled)
        self.save_button.clicked.connect(self._save_and_close)
        self.cancel_button.clicked.connect(self.reject)
        self.test_button.clicked.connect(self._test_webhook)

    def _load_settings(self):
        """현재 설정을 UI에 로드"""
        self.shake_checkbox.setChecked(self.settings.shake_enabled)
        self.google_chat_checkbox.setChecked(self.settings.google_chat_enabled)
        self.webhook_input.setText(self.settings.google_chat_webhook_url)
        self._update_input_state()

    def _on_checkbox_toggled(self, checked: bool):
        """체크박스 상태 변경 시 입력 필드 활성화/비활성화"""
        self._update_input_state()

    def _update_input_state(self):
        """체크박스 상태에 따라 입력 필드 활성화/비활성화"""
        enabled = self.google_chat_checkbox.isChecked()
        self.webhook_input.setEnabled(enabled)
        self.test_button.setEnabled(enabled)

    def _test_webhook(self):
        """웹훅 테스트 메시지 전송 (별도 스레드에서 실행)"""
        print("🔧 테스트 버튼 클릭됨")

        url = self.webhook_input.text().strip()
        print(f"🔧 입력된 URL: {url[:50]}..." if len(url) > 50 else f"🔧 입력된 URL: {url}")

        if not url:
            print("⚠ URL이 비어있음")
            QMessageBox.warning(self, "경고", "웹훅 URL을 입력해주세요.")
            return

        # 따옴표 제거
        url = url.strip('"').strip("'")
        print(f"🔧 정리된 URL: {url[:50]}..." if len(url) > 50 else f"🔧 정리된 URL: {url}")

        # 버튼 비활성화 (중복 클릭 방지)
        self.test_button.setEnabled(False)
        self.test_button.setText("전송중...")

        # 시그널 객체 생성
        self._test_signals = TestWorkerSignals()
        self._test_signals.finished.connect(self._on_test_finished)

        # 원래 설정 저장
        self._original_url = self.settings.google_chat_webhook_url
        self._original_enabled = self.settings.google_chat_enabled
        self._test_url = url

        # 별도 스레드에서 테스트 실행
        def run_test():
            try:
                # 임시로 설정 적용
                self.settings.google_chat_webhook_url = url
                self.settings.google_chat_enabled = True

                # 테스트 메시지 전송
                print("🔧 테스트 메시지 전송 시도...")
                success = self.google_chat.send_message("🔔 Maya Texture Converter 테스트 알림입니다.")
                print(f"🔧 전송 결과: {'성공' if success else '실패'}")

                # 원래 설정 복구
                self.settings.google_chat_webhook_url = self._original_url
                self.settings.google_chat_enabled = self._original_enabled

                # 결과 시그널 발생
                self._test_signals.finished.emit(success)
            except Exception as e:
                print(f"⚠ 테스트 중 오류: {e}")
                self.settings.google_chat_webhook_url = self._original_url
                self.settings.google_chat_enabled = self._original_enabled
                self._test_signals.finished.emit(False)

        thread = threading.Thread(target=run_test, daemon=True)
        thread.start()

    def _on_test_finished(self, success: bool):
        """테스트 완료 시 호출"""
        # 버튼 다시 활성화
        self.test_button.setEnabled(True)
        self.test_button.setText("테스트")

        if success:
            QMessageBox.information(self, "성공", "테스트 메시지가 전송되었습니다.\nGoogle Chat을 확인해주세요.")
        else:
            QMessageBox.warning(self, "실패", "메시지 전송에 실패했습니다.\n웹훅 URL을 확인해주세요.")

    def _save_and_close(self):
        """설정 저장 후 다이얼로그 닫기"""
        # 설정 저장
        self.settings.shake_enabled = self.shake_checkbox.isChecked()
        self.settings.google_chat_enabled = self.google_chat_checkbox.isChecked()
        self.settings.google_chat_webhook_url = self.webhook_input.text().strip()

        if self.settings.save_settings():
            print("✓ 설정 저장 완료")
            self.accept()
        else:
            QMessageBox.warning(self, "오류", "설정 저장에 실패했습니다.")


def show_settings_dialog(parent=None) -> bool:
    """
    설정 다이얼로그 표시

    Args:
        parent: 부모 위젯

    Returns:
        저장 여부 (True: 저장됨, False: 취소됨)
    """
    dialog = SettingsDialog(parent)
    result = dialog.exec()
    return result == QDialog.Accepted
