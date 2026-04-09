#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
X_Proxy Workflow 완전한 예제
X_Proxy 버튼 → Submit Dialog → 렌더팜/로컬 처리
"""

import sys
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTreeWidget, QTreeWidgetItem, QPushButton, QMessageBox, QLabel
)
from PySide6.QtCore import Qt

from src.ui.submit_dialog import SubmitDialog
from src.services.xproxy_processor import (
    process_xproxy_local,
    process_xproxy_renderfarm
)


class XProxyWorkflowExample(QMainWindow):
    """X_Proxy Workflow 예제 윈도우"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("X_Proxy Workflow Example")
        self.setGeometry(100, 100, 1000, 600)

        # Central Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)

        # 설명 라벨
        info_label = QLabel(
            "X_Proxy 버튼 클릭 → 파일 자동 선택 → Submit Dialog → 렌더팜/로컬 처리"
        )
        info_label.setStyleSheet("color: #94a3b8; font-size: 12px; padding: 10px;")
        layout.addWidget(info_label)

        # Tree Widget 생성
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Asset", "SceneDesc", "X_Proxy 경로"])
        self.tree.setColumnWidth(0, 200)
        self.tree.setColumnWidth(1, 300)
        self.tree.setColumnWidth(2, 450)

        # 샘플 데이터 추가
        self._populate_sample_data()

        layout.addWidget(self.tree)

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
            QPushButton {
                background-color: #3b82f6;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 12px;
                font-weight: bold;
                padding: 8px 15px;
                min-height: 35px;
            }
            QPushButton:hover {
                background-color: #2563eb;
            }
        """)

    def _populate_sample_data(self):
        """샘플 데이터 추가 (X_Proxy 버튼 포함)"""
        sample_assets = [
            {
                'asset': 'kite',
                'scene_desc': 'tp_c0082ma_e200_kite',
                'xproxy_path': '/show/TPM2/X_proxy/p46_tpmovie/master/ch/tp_c0082ma_e200_kite/tp_c0082ma_e200_kite_set.mb'
            },
            {
                'asset': 'romiDaily',
                'scene_desc': 'tp_c0078ma_e200_romi_daily',
                'xproxy_path': '/show/TPM2/X_proxy/p46_tpmovie/master/ch/tp_c0078ma_e200_romi_daily/tp_c0078ma_e200_romi_daily_set.mb'
            },
        ]

        for asset_data in sample_assets:
            item = QTreeWidgetItem(self.tree)
            item.setText(0, asset_data['asset'])
            item.setText(1, asset_data['scene_desc'])
            item.setText(2, asset_data['xproxy_path'])

            # 데이터 저장
            item.setData(0, Qt.UserRole, asset_data)

            # X_Proxy 버튼 추가
            xproxy_btn = QPushButton("X_Proxy")
            xproxy_btn.clicked.connect(
                lambda checked, item=item: self.on_xproxy_button_clicked(item)
            )

            # Tree Widget에 버튼 추가 (3번째 컬럼에 위젯으로 추가)
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(5, 2, 5, 2)
            btn_layout.addWidget(xproxy_btn)
            btn_layout.addStretch()

            self.tree.setItemWidget(item, 2, btn_widget)

    def on_xproxy_button_clicked(self, item):
        """X_Proxy 버튼 클릭 이벤트"""
        # 1. Asset 데이터 가져오기
        asset_data = item.data(0, Qt.UserRole)
        xproxy_path = asset_data['xproxy_path']

        print(f"\n✓ X_Proxy 버튼 클릭: {asset_data['asset']}")
        print(f"  파일: {xproxy_path}")

        # 2. Submit Dialog 표시
        dialog = SubmitDialog(selected_count=1, parent=self)
        result = dialog.exec()

        if result != SubmitDialog.Accepted:
            print("⏭  제출 취소됨")
            return

        # 3. 선택된 옵션 가져오기
        selected_option = dialog.get_selected_option()
        print(f"✓ 선택된 옵션: {selected_option}")

        if not selected_option:
            print("⏭  옵션 선택 안됨")
            return

        # 4. 렌더팜 or 로컬 처리
        if selected_option == "renderfarm":
            self._process_renderfarm(xproxy_path)
        elif selected_option == "local":
            self._process_local(xproxy_path)

    def _process_renderfarm(self, xproxy_path: str):
        """렌더팜 처리"""
        print("\n🚀 렌더팜 처리 시작...")
        print("=" * 80)

        # FTP 날짜 매핑 생성 (예제: 오늘 날짜 사용)
        from datetime import datetime
        today = datetime.now().strftime("%y%m%d")
        date_ftp_map = {xproxy_path: today}

        job_id = process_xproxy_renderfarm(
            xproxy_paths=[xproxy_path],
            scan_mode="win",
            priority=100,
            date_ftp_map=date_ftp_map,  # FTP 날짜 매핑 전달
            print_alf=True,   # Alf 스크립트 출력
            dry_run=True      # DRY RUN 모드
        )

        if job_id:
            if job_id == "DRY_RUN":
                QMessageBox.information(
                    self,
                    "렌더팜 DRY RUN 완료",
                    f"Alf 스크립트 생성 완료\n\n"
                    f"파일: {xproxy_path}\n\n"
                    f"터미널에서 Alf 스크립트와 제출 명령어를 확인하세요."
                )
            else:
                QMessageBox.information(
                    self,
                    "렌더팜 제출 완료",
                    f"Tractor Job 제출 완료\n\nJob ID: {job_id}"
                )
        else:
            QMessageBox.critical(
                self,
                "렌더팜 제출 실패",
                "Tractor Job 제출에 실패했습니다."
            )

    def _process_local(self, xproxy_path: str):
        """로컬 처리"""
        print("\n🖥️  로컬 처리 시작...")
        print("=" * 80)

        success = process_xproxy_local(
            xproxy_path=xproxy_path,
            scan_mode="win",
            project="TPM2"
        )

        if success:
            QMessageBox.information(
                self,
                "로컬 처리 완료",
                f"Maya 검사 완료\n\n"
                f"파일: {xproxy_path}\n\n"
                f"터미널에서 실행 결과를 확인하세요."
            )
        else:
            QMessageBox.critical(
                self,
                "로컬 처리 실패",
                "Maya 검사에 실패했습니다."
            )


# ----------------------------------------------------------
# 실행
# ----------------------------------------------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = XProxyWorkflowExample()
    window.show()
    sys.exit(app.exec())
