#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tree Widget + Tractor 통합 예제
체크박스 선택 → Submit Dialog → Tractor 제출
"""

import sys
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QTreeWidget, QTreeWidgetItem, QPushButton, QMessageBox
)
from PySide6.QtCore import Qt

from src.ui.submit_dialog import SubmitDialog
from src.services.tractor_helper import submit_to_tractor


class TractorTreeExample(QMainWindow):
    """Tree Widget + Tractor 통합 예제 윈도우"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tractor Submit Example")
        self.setGeometry(100, 100, 800, 600)

        # Central Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)

        # Tree Widget 생성
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Asset", "Type", "FTP Date", "Scene Path"])
        self.tree.setColumnWidth(0, 150)
        self.tree.setColumnWidth(1, 80)
        self.tree.setColumnWidth(2, 100)
        self.tree.setColumnWidth(3, 400)

        # 샘플 데이터 추가
        self._populate_sample_data()

        layout.addWidget(self.tree)

        # Tractor 변환 버튼
        submit_btn = QPushButton("Tractor 변환")
        submit_btn.setMinimumHeight(40)
        submit_btn.setStyleSheet("""
            QPushButton {
                background-color: #3b82f6;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2563eb;
            }
        """)
        submit_btn.clicked.connect(self.on_tractor_submit)

        layout.addWidget(submit_btn)

        # 다크 테마
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1e293b;
            }
            QTreeWidget {
                background-color: #0f172a;
                color: #f1f5f9;
                border: 1px solid #334155;
                font-size: 12px;
            }
            QTreeWidget::item {
                padding: 5px;
            }
            QTreeWidget::item:selected {
                background-color: #3b82f6;
            }
        """)

    def _populate_sample_data(self):
        """샘플 데이터 추가 (체크박스 포함)"""
        sample_assets = [
            {
                'asset': 'bg001',
                'type': 'bg',
                'ftp_date': '251103',
                'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb'
            },
            {
                'asset': 'bg002',
                'type': 'bg',
                'ftp_date': '251106',
                'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251106/bg/bg002.mb'
            },
            {
                'asset': 'ch001',
                'type': 'ch',
                'ftp_date': '251106',
                'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251106/ch/ch001.mb'
            },
            {
                'asset': 'ch002',
                'type': 'ch',
                'ftp_date': '251119',
                'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251119/ch/ch002.mb'
            },
        ]

        for asset_data in sample_assets:
            item = QTreeWidgetItem(self.tree)
            item.setText(0, asset_data['asset'])
            item.setText(1, asset_data['type'])
            item.setText(2, asset_data['ftp_date'])
            item.setText(3, asset_data['scene_path'])
            item.setCheckState(0, Qt.Unchecked)  # 체크박스 추가

            # 데이터 저장
            item.setData(0, Qt.UserRole, asset_data)

    def get_checked_assets(self):
        """체크박스로 선택된 Asset 데이터 반환"""
        checked_assets = []

        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            if item.checkState(0) == Qt.Checked:
                asset_data = item.data(0, Qt.UserRole)
                checked_assets.append(asset_data)

        return checked_assets

    def on_tractor_submit(self):
        """Tractor 변환 버튼 클릭 이벤트"""
        # 1. 체크박스로 선택된 Asset 가져오기
        checked_assets = self.get_checked_assets()

        if not checked_assets:
            QMessageBox.warning(
                self,
                "선택 없음",
                "체크박스로 Asset을 선택하세요."
            )
            return

        print(f"\n✓ 선택된 Asset: {len(checked_assets)}개")
        for asset in checked_assets:
            print(f"  - {asset['asset']} ({asset['type']})")

        # 2. Submit Dialog 표시
        dialog = SubmitDialog(selected_count=len(checked_assets), parent=self)
        result = dialog.exec()

        if result != SubmitDialog.Accepted:
            print("⏭  제출 취소됨")
            return

        # 3. 선택된 옵션 가져오기
        selected_option = dialog.get_selected_option()
        print(f"\n✓ 선택된 옵션: {selected_option}")

        if not selected_option:
            print("⏭  옵션 선택 안됨")
            return

        # 4. Tractor 제출
        print(f"\n🚀 Tractor 제출 시작 ({selected_option})...")
        print("=" * 80)

        job_id = submit_to_tractor(
            assets=checked_assets,
            target=selected_option,  # "x_proxy" 또는 "x_master"
            priority=150,
            print_alf=True,   # Alf 스크립트 출력
            dry_run=True      # DRY RUN 모드 (실제 제출 안함)
        )

        if job_id:
            if job_id == "DRY_RUN":
                QMessageBox.information(
                    self,
                    "DRY RUN 완료",
                    f"Alf 스크립트 생성 완료\n\n"
                    f"선택된 Asset: {len(checked_assets)}개\n"
                    f"Target: {selected_option}\n\n"
                    f"터미널에서 Alf 스크립트와 제출 명령어를 확인하세요."
                )
            else:
                QMessageBox.information(
                    self,
                    "제출 완료",
                    f"Tractor Job 제출 완료\n\nJob ID: {job_id}"
                )
        else:
            QMessageBox.critical(
                self,
                "제출 실패",
                "Tractor Job 제출에 실패했습니다."
            )


# ----------------------------------------------------------
# 실행
# ----------------------------------------------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TractorTreeExample()
    window.show()
    sys.exit(app.exec())
