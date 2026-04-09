#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Submit Dialog
Tractor 렌더팜 제출 옵션 선택 다이얼로그
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
)
from PySide6.QtCore import Qt


class SubmitDialog(QDialog):
    """
    Tractor 제출 옵션 선택 다이얼로그

    Returns:
        str: "x_proxy", "x_master", 또는 None (Cancel)
    """

    def __init__(self, selected_count: int = 0, parent=None):
        super().__init__(parent)
        self.selected_option = None
        self.selected_count = selected_count
        self._setup_ui()

    def _setup_ui(self):
        """UI 구성"""
        self.setWindowTitle("Tractor 렌더팜 제출")
        self.setMinimumWidth(400)
        self.setMinimumHeight(200)

        # 메인 레이아웃
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        # 제목 라벨
        title_label = QLabel("렌더팜 제출 경로를 선택하세요")
        title_label.setStyleSheet("""
            font-size: 16px;
            font-weight: bold;
            color: #f1f5f9;
        """)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # 선택된 항목 수 표시
        count_label = QLabel(f"선택된 Asset: {self.selected_count}개")
        count_label.setStyleSheet("""
            font-size: 14px;
            color: #94a3b8;
        """)
        count_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(count_label)

        layout.addSpacing(10)

        # 버튼 레이아웃
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)

        # Cancel 버튼
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setMinimumHeight(45)
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #475569;
                color: #f1f5f9;
                border: none;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #64748b;
            }
        """)
        cancel_btn.clicked.connect(self.reject)

        # 렌더팜 버튼
        renderfarm_btn = QPushButton("렌더팜")
        renderfarm_btn.setMinimumHeight(45)
        renderfarm_btn.setStyleSheet("""
            QPushButton {
                background-color: #3b82f6;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #2563eb;
            }
        """)
        renderfarm_btn.clicked.connect(lambda: self._on_submit("renderfarm"))

        # 로컬 버튼
        local_btn = QPushButton("로컬")
        local_btn.setMinimumHeight(45)
        local_btn.setStyleSheet("""
            QPushButton {
                background-color: #10b981;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #059669;
            }
        """)
        local_btn.clicked.connect(lambda: self._on_submit("local"))

        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(renderfarm_btn)
        button_layout.addWidget(local_btn)

        layout.addLayout(button_layout)

        # 다이얼로그 스타일
        self.setStyleSheet("""
            QDialog {
                background-color: #1e293b;
            }
        """)

    def _on_submit(self, option: str):
        """제출 옵션 선택"""
        self.selected_option = option
        self.accept()

    def get_selected_option(self) -> str:
        """선택된 옵션 반환"""
        return self.selected_option
