# -*- coding: utf-8 -*-
"""
UI 관련 유틸리티 함수 모음 (헤더 폭, Quick Info, Workflow 카드, Priority 에디터)
컨트롤러와 분리하여 View 관련 세부 로직을 모듈화
"""

from __future__ import annotations

from typing import List

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QTreeWidget, QWidget

from src.models.tab_data_manager import TabDataManager


def setup_tree_header_widths(tree: QTreeWidget):
    """헤더 폭을 고정하여 데이터가 잘리지 않도록 함"""
    if not tree:
        return

    # 0:SELECT, 1:FILE NAME, 2:FTP Asset, 3:TYPE, 4:DATE(ftp), 5:STATUS, 6:X_PROXY, 7:X_MASTER, 8:PROGRESS
    column_widths = [70, 265, 338, 70, 90, 90, 90, 90, 80]  # X_PROXY, X_MASTER: 90px 동일

    for idx, width in enumerate(column_widths):
        if idx < tree.columnCount():
            tree.setColumnWidth(idx, width)

    print(f"✓ Header widths adjusted for {tree.objectName()}")


def setup_workflow_card_filters(window, tree_controllers):
    """Workflow 카드 버튼을 필터에 연결"""
    workflow_mapping = {
        "cardWorkflowAll": "all",
        "cardWorkflowProcessing": "processing",
        "cardWorkflowCompleted": "completed",
    }

    def create_handler(filter_type):
        def handler():
            for controller in tree_controllers:
                controller.apply_filter(filter_type)
            print(f"✓ Workflow card filtered to: {filter_type}")
        return handler

    for card_name, filter_type in workflow_mapping.items():
        card = window.findChild(QPushButton, card_name)
        if card:
            card.setEnabled(True)
            card.clicked.connect(create_handler(filter_type))
            print(f"✓ Connected {card_name} to {filter_type} filter")


def populate_quick_info(window: QWidget):
    """Quick Info 패널에 데이터를 채움"""
    quick_info_widget = window.findChild(QWidget, "quickInfo")
    if not quick_info_widget:
        print("⚠ quickInfo widget not found")
        return

    labels: List[QLabel] = quick_info_widget.findChildren(QLabel)
    if len(labels) < 5:
        return

    total = len(TabDataManager.TAB1_TRACTOR_DATA)
    completed = len([d for d in TabDataManager.TAB1_TRACTOR_DATA if d[2] == "DONE"])
    processing = len([d for d in TabDataManager.TAB1_TRACTOR_DATA if d[2] == "RUNNING"])
    failed = len([d for d in TabDataManager.TAB1_TRACTOR_DATA if d[2] == "FAILED"])

    labels[1].setText(f"Total Files: {total}")
    labels[2].setText(f"Completed: {completed}")
    labels[3].setText(f"Processing: {processing}")
    labels[4].setText(f"Failed: {failed}")
    print("✓ Quick Info populated")


def setup_priority_editor(window):
    """Priority 입력 위젯에 포커스/엔터 이벤트 처리 연결"""
    print("\n[Task 4] Setting up Priority editor...")

    line = window.findChild(QLineEdit, "priorityLineEdit_1")
    if not line:
        print("⚠ priorityLineEdit_1 not found")
        return

    default_text = "Priority:100"
    line.setText(default_text)

    state = {"last_value": default_text}

    class PriorityEventFilter(QObject):
        def eventFilter(self, obj, event):
            if obj is line:
                if event.type() == QEvent.FocusIn:
                    print(f"[Priority Editor] Focus IN - Current text: '{line.text()}'")
                    line.setText("")
                    print(f"[Priority Editor] Focus IN - After clear: '{line.text()}'")
                elif event.type() == QEvent.FocusOut:
                    print(f"[Priority Editor] Focus OUT - Current text: '{line.text().strip()}'")
                    if line.text().strip() == "":
                        line.setText(state["last_value"])
                        print(f"[Priority Editor] Focus OUT - Empty, restored to: '{state['last_value']}'")
                    else:
                        print(f"[Priority Editor] Focus OUT - Has text, keeping: '{line.text()}'")
            return False

    def on_return_pressed():
        txt = line.text().strip()
        print(f"[Priority Editor] Return PRESSED - Input: '{txt}'")
        if txt.isdigit():
            new_text = f"Priority:{txt}"
            line.setText(new_text)
            state["last_value"] = new_text
            print(f"[Priority Editor] Return PRESSED - Valid number, set to: '{new_text}'")
        else:
            line.setText(state["last_value"])
            print(f"[Priority Editor] Return PRESSED - Invalid input, restored to: '{state['last_value']}'")
        line.clearFocus()
        print(f"[Priority Editor] Return PRESSED - Focus cleared")

    event_filter = PriorityEventFilter(window)
    line.installEventFilter(event_filter)
    line.returnPressed.connect(on_return_pressed)

    print("✓ Priority editor setup complete (priorityLineEdit_1)")
