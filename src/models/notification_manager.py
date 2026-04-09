#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SQLite 기반 알림 데이터 관리 모델
알림 저장, 조회, 미읽음 상태 관리 - SQLite 버전
"""

import os
import json
import glob
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
from PySide6.QtSql import QSqlDatabase, QSqlQuery
from PySide6.QtCore import QObject, Signal

# FTP 입고 알림 저장 디렉토리
FTP_MESSAGES_DIR = "/core/log/crondtool/messages"


class NotificationManager(QObject):
    """SQLite 기반 알림 데이터를 관리하는 싱글톤 매니저"""

    notifications_changed = Signal()

    def __init__(self):
        super().__init__()
        self.notification_dir = Path.home() / ".mayaDataConverter" / "notifications"
        self.notification_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = str(self.notification_dir / "notifications.db")

        self._init_database()

    def _init_database(self):
        """SQLite 데이터베이스 초기화"""
        # SQLite 데이터베이스 연결
        self.db = QSqlDatabase.addDatabase("QSQLITE", "notifications_db")
        self.db.setDatabaseName(self.db_path)

        if not self.db.open():
            print(f"⚠ 데이터베이스 연결 실패: {self.db.lastError().text()}")
            return

        # 테이블 생성
        query = QSqlQuery(self.db)
        create_table = """
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            type TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            read INTEGER DEFAULT 0
        )
        """

        if not query.exec(create_table):
            print(f"⚠ 테이블 생성 실패: {query.lastError().text()}")
        else:
            print("✓ SQLite 데이터베이스 초기화 완료")

    def add_notification(self, title: str, message: str, notification_type: str = "info") -> Dict:
        """
        새 알림 추가

        Args:
            title: 알림 제목
            message: 알림 메시지
            notification_type: 알림 타입 (info, success, warning, error)

        Returns:
            생성된 알림 딕셔너리
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        query = QSqlQuery(self.db)
        query.prepare("""
            INSERT INTO notifications (title, message, type, timestamp, read)
            VALUES (?, ?, ?, ?, 0)
        """)
        query.addBindValue(title)
        query.addBindValue(message)
        query.addBindValue(notification_type)
        query.addBindValue(timestamp)

        if not query.exec():
            print(f"⚠ 알림 추가 실패: {query.lastError().text()}")
            return {}

        notification_id = query.lastInsertId()

        notification = {
            "id": notification_id,
            "title": title,
            "message": message,
            "type": notification_type,
            "timestamp": timestamp,
            "read": False
        }

        print(f"✓ 새 알림 추가: {title} (ID: {notification_id})")
        self.notifications_changed.emit()
        return notification

    def get_all_notifications(self) -> List[Dict]:
        """모든 알림 가져오기 (최신순)"""
        notifications = []

        query = QSqlQuery(self.db)
        if not query.exec("SELECT id, title, message, type, timestamp, read FROM notifications ORDER BY id DESC"):
            print(f"⚠ 알림 조회 실패: {query.lastError().text()}")
            return notifications

        while query.next():
            notification = {
                "id": query.value(0),
                "title": query.value(1),
                "message": query.value(2),
                "type": query.value(3),
                "timestamp": query.value(4),
                "read": bool(query.value(5))
            }
            notifications.append(notification)

        return notifications

    def get_unread_notifications(self) -> List[Dict]:
        """읽지 않은 알림만 가져오기"""
        notifications = []

        query = QSqlQuery(self.db)
        if not query.exec("SELECT id, title, message, type, timestamp, read FROM notifications WHERE read = 0 ORDER BY id DESC"):
            print(f"⚠ 읽지 않은 알림 조회 실패: {query.lastError().text()}")
            return notifications

        while query.next():
            notification = {
                "id": query.value(0),
                "title": query.value(1),
                "message": query.value(2),
                "type": query.value(3),
                "timestamp": query.value(4),
                "read": False
            }
            notifications.append(notification)

        return notifications

    def get_unread_count(self) -> int:
        """읽지 않은 알림 개수"""
        query = QSqlQuery(self.db)
        if not query.exec("SELECT COUNT(*) FROM notifications WHERE read = 0"):
            print(f"⚠ 알림 개수 조회 실패: {query.lastError().text()}")
            return 0

        if query.next():
            return query.value(0)
        return 0

    def mark_as_read(self, notification_id: int):
        """알림을 읽음으로 표시"""
        query = QSqlQuery(self.db)
        query.prepare("UPDATE notifications SET read = 1 WHERE id = ?")
        query.addBindValue(notification_id)

        if not query.exec():
            print(f"⚠ 알림 읽음 처리 실패: {query.lastError().text()}")
        else:
            print(f"✓ 알림 {notification_id} 읽음 처리")
            self.notifications_changed.emit()

    def mark_all_as_read(self):
        """모든 알림을 읽음으로 표시"""
        query = QSqlQuery(self.db)
        if not query.exec("UPDATE notifications SET read = 1"):
            print(f"⚠ 모든 알림 읽음 처리 실패: {query.lastError().text()}")
        else:
            print("✓ 모든 알림 읽음 처리")
            self.notifications_changed.emit()

    def clear_all(self):
        """모든 알림 삭제"""
        query = QSqlQuery(self.db)
        if not query.exec("DELETE FROM notifications"):
            print(f"⚠ 모든 알림 삭제 실패: {query.lastError().text()}")
        else:
            print("✓ 모든 알림 삭제됨")
            self.notifications_changed.emit()

    def clear_old_notifications(self, days: int = 30):
        """오래된 알림 삭제 (기본 30일)"""
        cutoff_timestamp = datetime.now().timestamp() - (days * 24 * 60 * 60)
        cutoff_date = datetime.fromtimestamp(cutoff_timestamp).strftime("%Y-%m-%d %H:%M:%S")

        # 삭제할 알림 개수 조회
        count_query = QSqlQuery(self.db)
        count_query.prepare("SELECT COUNT(*) FROM notifications WHERE timestamp < ?")
        count_query.addBindValue(cutoff_date)

        removed_count = 0
        if count_query.exec() and count_query.next():
            removed_count = count_query.value(0)

        if removed_count > 0:
            # 오래된 알림 삭제
            delete_query = QSqlQuery(self.db)
            delete_query.prepare("DELETE FROM notifications WHERE timestamp < ?")
            delete_query.addBindValue(cutoff_date)

            if not delete_query.exec():
                print(f"⚠ 오래된 알림 삭제 실패: {delete_query.lastError().text()}")
            else:
                print(f"✓ {removed_count}개 오래된 알림 삭제됨")

    def load_ftp_notifications(self, days: int = 7) -> int:
        """
        FTP 입고 알림 파일을 읽어서 DB에 추가 (중복 방지)

        Args:
            days: 최근 N일 이내 알림만 로드

        Returns:
            새로 추가된 알림 개수
        """
        if not os.path.exists(FTP_MESSAGES_DIR):
            print(f"⚠ FTP 메시지 디렉토리 없음: {FTP_MESSAGES_DIR}")
            return 0

        # 최근 N일 이내만
        cutoff = datetime.now() - timedelta(days=days)
        added_count = 0

        # ftp_*.json 파일 스캔
        pattern = os.path.join(FTP_MESSAGES_DIR, "ftp_*.json")
        for filepath in glob.glob(pattern):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # timestamp 확인
                ts_str = data.get('timestamp', '')
                if not ts_str:
                    continue

                ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
                if ts < cutoff:
                    continue  # 오래된 알림 스킵

                # 중복 확인 (같은 timestamp + 같은 message)
                ftp_date = data.get('ftp_date', '')
                assets = data.get('assets', [])
                message = data.get('message', f"FTP 입고: {len(assets)}개 에셋")
                title = f"📦 FTP 입고 ({ftp_date})"

                # DB에서 중복 확인
                check_query = QSqlQuery(self.db)
                check_query.prepare("SELECT COUNT(*) FROM notifications WHERE timestamp = ? AND title = ?")
                check_query.addBindValue(ts_str)
                check_query.addBindValue(title)

                if check_query.exec() and check_query.next():
                    if check_query.value(0) > 0:
                        continue  # 이미 존재하면 스킵

                # 새 알림 추가
                asset_list = ", ".join(assets[:5])
                if len(assets) > 5:
                    asset_list += f" 외 {len(assets) - 5}개"

                full_message = f"{message}\n에셋: {asset_list}"

                # DB에 직접 삽입 (add_notification 대신 - Signal 발생 최소화)
                insert_query = QSqlQuery(self.db)
                insert_query.prepare("""
                    INSERT INTO notifications (title, message, type, timestamp, read)
                    VALUES (?, ?, ?, ?, 0)
                """)
                insert_query.addBindValue(title)
                insert_query.addBindValue(full_message)
                insert_query.addBindValue("ftp_incoming")
                insert_query.addBindValue(ts_str)

                if insert_query.exec():
                    added_count += 1
                    print(f"✓ FTP 알림 추가: {title}")

            except Exception as e:
                print(f"⚠ FTP 알림 파일 읽기 실패 ({filepath}): {e}")

        if added_count > 0:
            print(f"✓ {added_count}개 FTP 입고 알림 로드됨")
            self.notifications_changed.emit()

        return added_count

    def __del__(self):
        """데이터베이스 연결 종료"""
        if hasattr(self, 'db') and self.db.isOpen():
            self.db.close()
            QSqlDatabase.removeDatabase("notifications_db")


# 싱글톤 인스턴스
_notification_manager_instance: Optional[NotificationManager] = None


def get_notification_manager() -> NotificationManager:
    """NotificationManager 싱글톤 인스턴스 반환"""
    global _notification_manager_instance
    if _notification_manager_instance is None:
        _notification_manager_instance = NotificationManager()
    return _notification_manager_instance
