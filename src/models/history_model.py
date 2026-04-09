#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
History Table Model - QTableView용 가상화된 Model
데이터만 저장하고 필요한 부분만 렌더링 (메모리 효율적)
"""

from PySide6.QtCore import QAbstractTableModel, Qt, QModelIndex
from PySide6.QtGui import QColor


class HistoryTableModel(QAbstractTableModel):
    """히스토리 데이터를 위한 가상화된 테이블 모델

    QTreeWidgetItem을 생성하지 않고 데이터만 저장하여 메모리 절약
    화면에 보이는 행만 렌더링 (가상화)
    """

    # 컬럼 정의
    COLUMNS = [
        "No", "ASSET", "SCENE PATH", "STATUS",
        "LAST CONVERT", "SCENE MTIME", "LATEST", "JOB ID"
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = []  # 실제 데이터 (Python 리스트)

    def rowCount(self, parent=QModelIndex()):
        """행 개수 반환"""
        return len(self._data)

    def columnCount(self, parent=QModelIndex()):
        """컬럼 개수 반환"""
        return len(self.COLUMNS)

    def data(self, index, role=Qt.DisplayRole):
        """셀 데이터 반환 (화면에 보이는 부분만 호출됨)"""
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()

        if row >= len(self._data) or row < 0:
            return None

        item_data = self._data[row]  # (asset, path, status, last_convert, mtime, latest, job_id)

        # 텍스트 표시
        if role == Qt.DisplayRole:
            if col == 0:  # SELECT (행 번호 표시)
                return str(row + 1)
            elif col == 1:  # ASSET
                return item_data[0]
            elif col == 2:  # SCENE PATH
                return item_data[1]
            elif col == 3:  # STATUS
                return item_data[2]
            elif col == 4:  # LAST CONVERT
                return item_data[3]
            elif col == 5:  # SCENE MTIME
                return item_data[4]
            elif col == 6:  # LATEST
                return "✓" if item_data[5] else "✗"
            elif col == 7:  # JOB ID
                return item_data[6]

        # 색상 (STATUS 컬럼만)
        elif role == Qt.ForegroundRole and col == 3:
            status = item_data[2]
            status_colors = {
                "QUEUED": QColor("#3498DB"),
                "RUNNING": QColor("#F39C12"),
                "DONE": QColor("#27AE60"),
                "FAILED": QColor("#E74C3C"),
            }
            return status_colors.get(status, QColor("#888888"))

        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        """헤더 데이터 반환"""
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            if section < len(self.COLUMNS):
                return self.COLUMNS[section]
        return None

    def setData(self, data):
        """데이터 설정 (전체 교체)"""
        self.beginResetModel()
        self._data = data
        self.endResetModel()
        print(f"[HistoryTableModel] ✅ 히스토리 데이터 로드 완료: {len(self._data)}개 항목")

    def appendData(self, item):
        """데이터 추가"""
        row = len(self._data)
        self.beginInsertRows(QModelIndex(), row, row)
        self._data.append(item)
        self.endInsertRows()

    def clearData(self):
        """데이터 전체 삭제"""
        self.beginResetModel()
        self._data = []
        self.endResetModel()
