#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Maya Texture Converter - Controller 중심 프로그램 진입점
View(.ui), Controller, Model을 명확하게 분리하여 MVC 패턴 구조로 실행
"""

import os
import socket
import sys
from datetime import datetime
import getpass
from pathlib import Path
from typing import Callable, Optional
import random

from PySide6.QtCore import QFile, Qt, QPropertyAnimation, QSequentialAnimationGroup, QEasingCurve, QPoint, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QApplication, QTreeWidget, QLabel, QMessageBox, QPushButton, QTabWidget

from src.controllers.tree_view_controller import TreeViewController
from src.controllers.filter_button_controller import FilterButtonController
from src.controllers.sidebar_controller import setup_sidebar_controllers
from src.controllers.ui_helpers import (
    setup_tree_header_widths,
    populate_quick_info,
    setup_priority_editor,
    setup_workflow_card_filters,
)
from src.models.history_manager import HistoryManager
from src.models.tab_data_manager import TabDataManager
from src.models.task_repository import TaskRepository
from src.models.notification_manager import get_notification_manager
from src.services.service_initializer import get_service_initializer
from src.services.websocket_client import WebSocketClient
from src.services.google_chat_service import get_google_chat_service
from src.services.settings_manager import get_settings_manager
from src.ui.notification_panel_pyside import NotificationPanel
from src.controllers.settings_dialog_controller import show_settings_dialog


def load_ui():
    """QUiLoader로 .ui 파일을 여는 View 책임"""
    project_root = Path.cwd()
    ui_file_path = project_root / "ui" / "maya_converter_with_styles.ui"

    if not ui_file_path.exists():
        raise FileNotFoundError(f"UI file not found: {ui_file_path}")

    # print(f"Loading UI: {ui_file_path}")

    ui_file = QFile(str(ui_file_path))
    if not ui_file.open(QFile.ReadOnly):
        raise IOError(f"Cannot open UI file: {ui_file_path}")

    loader = QUiLoader()
    window = loader.load(ui_file, None)
    ui_file.close()

    if not window:
        raise RuntimeError("Failed to load UI")

    # print(f"✓ UI loaded: {type(window).__name__}")
    return window


def shake_window(window, duration_ms: int = 500, intensity: int = 25, on_finished: Optional[Callable] = None):
    """
    윈도우를 랜덤하게 흔드는 애니메이션 (나중에 옵션으로 분리 예정)

    Args:
        window: 흔들 윈도우 위젯
        duration_ms: 흔들림 총 시간 (밀리초)
        intensity: 흔들림 강도 (픽셀)
    """
    if not window:
        return

    # 현재 윈도우 위치 저장
    original_pos = window.pos()

    # 애니메이션 그룹 생성
    animation_group = QSequentialAnimationGroup()

    # 0.5초 동안 20번 빠르게 흔들기 (25ms 간격)
    shake_count = 20
    step_duration = duration_ms // shake_count  # 500ms / 20 = 25ms

    for i in range(shake_count):
        # 랜덤하게 상하좌우로 이동 (더 격렬하게)
        offset_x = random.randint(-intensity, intensity)
        offset_y = random.randint(-intensity, intensity)
        target_pos = QPoint(original_pos.x() + offset_x, original_pos.y() + offset_y)

        # 각 단계별 애니메이션 (25ms로 빠르게)
        anim = QPropertyAnimation(window, b"pos")
        anim.setDuration(step_duration)  # 25ms
        anim.setStartValue(window.pos())
        anim.setEndValue(target_pos)
        anim.setEasingCurve(QEasingCurve.InOutQuad)

        animation_group.addAnimation(anim)

    # 마지막에 원래 위치로 복귀 (빠르게)
    final_anim = QPropertyAnimation(window, b"pos")
    final_anim.setDuration(step_duration)  # 25ms
    final_anim.setStartValue(window.pos())
    final_anim.setEndValue(original_pos)
    final_anim.setEasingCurve(QEasingCurve.InOutQuad)
    animation_group.addAnimation(final_anim)

    # 애니메이션 시작
    animation_group.start()

    # 애니메이션 객체가 삭제되지 않도록 윈도우에 저장
    window._shake_animation = animation_group

    if on_finished:
        animation_group.finished.connect(lambda: on_finished() if on_finished else None)

    print("✓ Window shake animation started")


def main():
    """애플리케이션 엔트리 포인트"""
    # print("=" * 60)
    # print("Maya Texture Converter - Text-Based Status Display")
    # print("=" * 60)

    # 서비스 초기화
    # print("\n[Services] Initializing external services...")
    service_init = get_service_initializer()

    # Shotgun 초기화 (실패해도 앱은 계속 실행)
    shotgun_initialized = service_init.initialize_shotgun()

    if shotgun_initialized:
        shotgun_service = service_init.get_shotgun_service()
        project = service_init.get_project_from_env()

        # if project:
        #     print(f"✓ Shotgun 기준 프로젝트: {project['id']}")

        # 전체 Asset 데이터 조회 (주석 처리)
        # print("\n" + "=" * 80)
        # print("🔍 ShotGrid 전체 Asset 조회 (get_project_assets)")
        # print("=" * 80)
        # try:
        #     all_assets = service_init.get_project_assets(limit=0)  # 전체 조회
        #     print(f"✓ 전체 Asset 개수: {len(all_assets)}")
        #     print("\n[RAW ASSET DATA - 전체 91개 에셋]:")
        #     print("-" * 80)
        #     import pprint
        #     pp = pprint.PrettyPrinter(indent=2, width=100)
        #     for i, asset in enumerate(all_assets, 1):
        #         print(f"\n[{i}] Asset ID: {asset.get('id')}, Code: {asset.get('code')}")
        #         pp.pprint(asset)
        #     print("\n" + "=" * 80)
        # except Exception as exc:
        #     error_log = Path('/tmp/shotgun_error.log')
        #     error_msg = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] Asset 조회 실패: {exc}\n"
        #     existing = error_log.read_text() if error_log.exists() else ""
        #     error_log.write_text(existing + error_msg)
        #     print(f"⚠ Asset 조회 실패: {exc} (자세한 내용: {error_log})")
    # else:
    #     print("⚠ Shotgun integration disabled")

    app = QApplication(sys.argv)
    window = load_ui()

    # Tab 2, 3 비활성화 (개발 중)
    main_tab_widget = window.findChild(QTabWidget, "mainTabWidget")
    if main_tab_widget:
        # Tab 인덱스: 0=Tab1, 1=Tab2, 2=Tab3
        main_tab_widget.setTabEnabled(1, False)  # Tab 2 비활성화
        main_tab_widget.setTabEnabled(2, False)  # Tab 3 비활성화
        # print("✓ Tab 2, 3 disabled (개발 중)")
    # else:
    #     print("⚠ mainTabWidget not found")

    tree_widgets = []
    # Tab 1만 활성화 (Tab 2, 3은 개발 중)
    for suffix in range(1, 2):  # 1~1 (Tab 1만)
        tree = window.findChild(QTreeWidget, f"fileTree_{suffix}")
        if not tree:
            print(f"⚠ fileTree_{suffix} not found")
        else:
            tree_widgets.append(tree)

    # print(f"✓ Found {len(tree_widgets)} tree widgets (Tab 1 only, Tab 2-3 disabled)")

    num_tabs = len(tree_widgets)
    history_managers = [HistoryManager(tab_index=i) for i in range(num_tabs)]
    task_repository = TaskRepository(history_managers)
    task_repository.sync_history()

    current_user = socket.gethostname()
    tree_controllers = [
        TreeViewController(tree_widgets[i], tab_index=i, task_repository=task_repository, tool_user=current_user)
        for i in range(num_tabs)
    ]
    # print(f"✓ TreeViewController initialized for {num_tabs} tabs (Tab 1 only)")

    # print("\n[Task 1] Initializing FilterController...")
    filter_controller = FilterButtonController(window, tree_controllers, history_managers, task_repository)
    filter_controller.setup()
    filter_controller.setup_search()  # 검색 필터 설정

    for controller in tree_controllers:
        controller.filter_controller = filter_controller

    # print("\n[Task 2] Loading initial data with 'all' filter (Asset view)...")
    filter_controller.apply_filter("all")

    # print("\n[Task 7] Adjusting header widths...")
    for tree in tree_widgets:
        setup_tree_header_widths(tree)

    # print("\n[Task 3] Populating Quick Info...")
    populate_quick_info(window)

    filter_controller.update_file_list_labels()
    filter_controller.update_file_counter_labels()

    setup_workflow_card_filters(window, tree_controllers)
    setup_priority_editor(window)

    # 사이드바 컨트롤러 설정 (FTP 데이터 기반 Quick Info 업데이트)
    sidebar_controllers = setup_sidebar_controllers(window, tree_widgets)

    user_label = window.findChild(QLabel, "userName")
    if user_label:
        hostname = socket.gethostname()
        user_label.setText(hostname)
        # print(f"✓ Set hostname: {hostname}")
    else:
        print("⚠ userName widget not found")

    # 설정 버튼 연결
    settings_button = window.findChild(QPushButton, "settingsButton_4")
    if settings_button:
        settings_button.clicked.connect(lambda: show_settings_dialog(window))
        print("✓ 설정 버튼 연결 완료")
    else:
        print("⚠ settingsButton_4 not found")

    # Refresh 버튼 연결 (ShotGrid 새로고침 - MVC 패턴)
    refresh_button = window.findChild(QPushButton, "refreshButton_1")
    if refresh_button:
        def on_refresh_clicked():
            """ShotGrid에서 데이터 다시 로드 후 현재 필터로 View 갱신"""
            print("\n🔄 ShotGrid 새로고침...")

            # 1. 모든 캐시 초기화
            service_init._asset_cache = None
            TabDataManager._ftp_assets_cache = None  # FTP 캐시도 초기화
            print("  - 캐시 초기화 완료 (ShotGrid + FTP)")

            # 2. TaskRepository 데이터 갱신 (load_shotgrid_assets() 호출됨)
            task_repository.refresh()

            # 3. 현재 필터 상태 유지하면서 View 갱신
            current_filter = filter_controller.current_filter or "all"
            print(f"  - 현재 필터: {current_filter}")
            filter_controller.apply_filter(current_filter)
            print("✓ 새로고침 완료\n")
        refresh_button.clicked.connect(on_refresh_clicked)
        print("✓ Refresh 버튼 연결 완료")

    # 설정 관리자 및 Google Chat 서비스 초기화
    settings_manager = get_settings_manager()
    google_chat = get_google_chat_service()

    # 알림 시스템 초기화
    # print("\n[Notification] Initializing notification system...")
    notification_manager = get_notification_manager()
    notification_panel = None
    update_bell_badge = None  # 벨 배지 업데이트 함수 참조

    # FTP 입고 알림 로드 (툴이 꺼져있을 때 놓친 알림)
    ftp_loaded = notification_manager.load_ftp_notifications(days=7)
    if ftp_loaded > 0:
        print(f"✓ {ftp_loaded}개 FTP 입고 알림 로드됨 (최근 7일)")

    # 종 아이콘 버튼 클릭 시 알림 패널 표시
    bell_button = window.findChild(QPushButton, "notificationButton")
    project_root = Path.cwd()
    default_bell_icon = QIcon(str(project_root / "ui" / "icon" / "bell.svg"))
    active_bell_icon = QIcon(str(project_root / "ui" / "icon" / "bell_active.svg"))

    notification_badge = None
    if bell_button:
        notification_badge = QLabel(bell_button)
        notification_badge.setFixedSize(10, 10)
        notification_badge.setStyleSheet("""
            QLabel {
                background-color: #fbbf24;
                border-radius: 5px;
                border: 1px solid rgba(30, 41, 59, 0.5);
            }
        """)
        notification_badge.raise_()
        def _position_badge():
            padding = 4
            x = bell_button.width() - notification_badge.width() - padding
            y = padding
            notification_badge.move(x, y)
        bell_button.resizeEvent = lambda event, orig=bell_button.resizeEvent: (orig(event), _position_badge())
        _position_badge()
        notification_badge.hide()

        def _update_bell_badge():
            """벨 버튼 배지 및 색상 업데이트"""
            unread_count = notification_manager.get_unread_count()

            if unread_count > 0:
                if notification_badge:
                    notification_badge.show()
                bell_button.setIcon(active_bell_icon)
                # print(f"✓ Bell badge updated: {unread_count} unread")
            else:
                if notification_badge:
                    notification_badge.hide()
                bell_button.setIcon(default_bell_icon)
                # print("✓ Bell badge cleared")

        notification_manager.notifications_changed.connect(_update_bell_badge)
        _update_bell_badge()

        def show_notification_panel():
            nonlocal notification_panel
            if notification_panel is None or not notification_panel.isVisible():
                notification_panel = NotificationPanel(notification_manager, window)
                notification_panel.setWindowTitle("알림")

                # 패널 닫힐 때 배지 업데이트
                notification_panel.panel_closed.connect(_update_bell_badge)

                notification_panel.show_at_button(bell_button)
                # 패널 열면 배지 업데이트 (읽음 처리될 수 있음)
                _update_bell_badge()
            else:
                notification_panel.raise_()
                notification_panel.activateWindow()

        bell_button.clicked.connect(show_notification_panel)

        # 외부에서 접근 가능하도록 함수 참조 저장
        update_bell_badge = _update_bell_badge

        # 초기 배지 업데이트
        update_bell_badge()
        # print("✓ Notification system initialized")
    else:
        print("⚠ notificationButton not found")

    # WebSocket client 초기화
    current_user = socket.gethostname()  # hostname 사용 (tractor_service.py와 동일)
    ws_client = WebSocketClient(user_id=current_user, tool_name="MayaConverter")
    shotgun_service = service_init.get_shotgun_service()

    # TreeViewController 체크박스 변경 시 WebSocket에 선택된 에셋 목록 전달
    def on_asset_selection_changed(checked_assets: list):
        """체크박스 선택 변경 시 WebSocket 클라이언트에 전달"""
        ws_client.update_selected_assets(checked_assets)

    # X_Master Copy 완료 시 ShotGrid 업데이트 콜백
    def on_xmaster_copy_completed(asset_code: str, current_date: str, scene_description: str):
        """
        X_Master Copy 완료 시 ShotGrid 필드 업데이트

        히스토리 형식: 해당 날짜 줄에 "->날짜(x_master)" 추가
        예: |251108(ftp)데이터입고->251108(x_proxy)->251108(x_master)
        """
        print(f"\n[X_Master Copy] ShotGrid 업데이트 시작: {asset_code}")

        # 1. ShotGrid에서 sg_vtool_current_working_proxy_date 값 조회
        asset_data = shotgun_service.get_asset_vtool_fields(asset_code)
        if not asset_data:
            print(f"✗ Asset {asset_code} 조회 실패, ShotGrid 업데이트 스킵")
            return

        proxy_date = asset_data.get('sg_vtool_current_working_proxy_date') or ""
        print(f"  sg_vtool_current_working_proxy_date: {proxy_date}")

        if not proxy_date:
            print(f"⚠ sg_vtool_current_working_proxy_date가 비어있습니다. 업데이트 스킵")
            return

        # 2. sg_vtool_current_working_proxy_date 값을 sg_vtool_current_working_date에 업데이트
        shotgun_service.update_asset_vtool_fields(
            asset_code=asset_code,
            status_list="x_master",  # 소문자 필수 (ShotGrid valid values)
            location_value="x_master",
            working_date=proxy_date,  # sg_vtool_current_working_proxy_date 값 사용
            working_proxy_date=None,  # X_Master 복사 시 Proxy 날짜는 업데이트하지 않음
            history_action="x_master",
            history_date=proxy_date,
            ftp_latest_date=None,
        )

        print(f"✓ ShotGrid 업데이트 완료: {asset_code} (working_date={proxy_date})")

        # UI 갱신
        for controller in tree_controllers:
            controller.refresh_asset_from_shotgrid(asset_code, shotgun_service)

    # X_Proxy 작업 시작 시 ShotGrid 업데이트 콜백
    def on_xproxy_job_started(asset_code: str, ftp_date: str, scene_description: str, mode: str):
        """
        X_Proxy 작업 시작 시 ShotGrid 필드 업데이트

        Args:
            asset_code: 에셋 코드
            ftp_date: FTP 날짜 (YYMMDD 형식) - 사용하지 않음, ShotGrid에서 조회
            scene_description: 씬 설명
            mode: 'local' 또는 'renderfarm'
        """
        print(f"\n[X_Proxy Job] ShotGrid 업데이트 시작: {asset_code}, mode={mode}")

        # 1. ShotGrid에서 sg_vtool_ftp_latest_date 값 조회
        asset_data = shotgun_service.get_asset_vtool_fields(asset_code)
        if not asset_data:
            print(f"✗ Asset {asset_code} 조회 실패, ShotGrid 업데이트 스킵")
            return

        ftp_latest_date = asset_data.get('sg_vtool_ftp_latest_date') or ""
        print(f"  sg_vtool_ftp_latest_date: {ftp_latest_date}")

        if not ftp_latest_date:
            print(f"⚠ sg_vtool_ftp_latest_date가 비어있습니다. 업데이트 스킵")
            return

        # 2. sg_vtool_ftp_latest_date 값을 sg_vtool_current_working_proxy_date에 업데이트
        shotgun_service.update_asset_vtool_fields(
            asset_code=asset_code,
            status_list="x_proxy",  # 소문자 필수 (ShotGrid valid values)
            location_value="x_proxy",
            working_date=None,  # X_Proxy 작업 시 working_date는 업데이트하지 않음
            working_proxy_date=ftp_latest_date,  # sg_vtool_ftp_latest_date 값 사용
            history_action="x_proxy",
            history_date=ftp_latest_date,
            ftp_latest_date=None,
        )

        print(f"✓ ShotGrid 업데이트 완료: {asset_code} (proxy_date={ftp_latest_date})")

        # UI를 ShotGrid 데이터로 갱신 (초기 로딩과 동일한 방식)
        for controller in tree_controllers:
            controller.refresh_asset_from_shotgrid(asset_code, shotgun_service)

    # 모든 TreeViewController에 콜백 설정
    for controller in tree_controllers:
        controller.set_check_changed_callback(on_asset_selection_changed)
        controller.on_xmaster_copy_completed = on_xmaster_copy_completed
        controller.on_xproxy_job_started = on_xproxy_job_started

    def _scene_basename(asset_name: str) -> str:
        return Path(asset_name).stem if asset_name else ""

    def _notify_tree_completion(
        scene_name: str,
        location_value: str,
        ftp_date: str,
        status_override: Optional[str] = None,
        highlight_button: bool = True,
        column_update: bool = True,
    ) -> Optional[str]:
        asset_code = None
        for controller in tree_controllers:
            found_code = controller.apply_job_notification(
                scene_name,
                location_value,
                ftp_date,
                status_override=status_override,
                highlight_button=highlight_button,
                column_update=column_update,
            )
            if found_code:
                asset_code = found_code
        return asset_code

    def _get_history_action(location_value: str) -> Optional[str]:
        """location_value를 history_action으로 변환"""
        low = location_value.lower()
        if low == "ftp":
            return "ftp"
        if "proxy" in low:
            return "x_proxy"
        if "master" in low:
            return "x_master"
        return None

    def _sync_shotgun_fields(
        asset_code: str,
        location_value: str,
        ftp_date: str,
        status_list: Optional[str] = None,
        ftp_latest_date: Optional[str] = None,
    ):
        """
        ShotGrid VTool 필드 동기화 (새 히스토리 형식 사용)

        히스토리 형식:
        |251108(ftp)데이터입고->251108(x_proxy)->251108(x_master)   ← 최신
        |251107(ftp)데이터입고->251107(x_proxy)->251107(x_master)   ← 예전
        """
        if not asset_code:
            return
        status = status_list or location_value.upper()
        working_date = ftp_date if "master" in location_value.lower() else None
        working_proxy_date = ftp_date if "proxy" in location_value.lower() else None
        history_action = _get_history_action(location_value)

        shotgun_service.update_asset_vtool_fields(
            asset_code=asset_code,
            status_list=status,
            location_value=location_value,
            working_date=working_date,
            working_proxy_date=working_proxy_date,
            history_action=history_action,
            history_date=ftp_date,
            ftp_latest_date=ftp_latest_date,
        )

    # WebSocket 시그널 핸들러 연결
    def bring_main_window_front():
        """Notification 발생 시 메인 윈도우를 최상단으로 유지."""
        if not window:
            return
        window.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        window.show()
        window.raise_()
        window.activateWindow()
        if window.isMinimized():
            window.setWindowState(window.windowState() & ~Qt.WindowMinimized | Qt.WindowActive)

        restore_called = False

        def restore_flag():
            nonlocal restore_called
            if restore_called:
                return
            restore_called = True
            if window:
                window.setWindowFlag(Qt.WindowStaysOnTopHint, False)
                window.show()

        QTimer.singleShot(600, restore_flag)
        return restore_flag

    def on_job_completed(job_id: str, status: str, assets: list, submitted_by: str, tool_name: str):
        """Tractor Job 완료 알림 처리"""

        printable_assets = [_scene_basename(a) for a in assets]
        asset_names = ", ".join(printable_assets[:3])
        if len(printable_assets) > 3:
            asset_names += f" 외 {len(printable_assets) - 3}개"
        title = f"[완료] {asset_names or '알림'}"
        # message = f"Job ID: {job_id}\n상태: {status}\n에셋: {asset_names}\n제출자: {submitted_by}"
        message = f"Date: {job_id}\n상태: {status}\n에셋: {asset_names}"
        notif_type = "success" if status == "DONE" else "error" if status == "FAILED" else "info"

        notification_manager.add_notification(title, message, notif_type)
        print(f"✓ [{tool_name}] Job {job_id} 완료 알림 추가: {status}")

        # Google Chat 알림 전송
        google_chat.send_job_completion(asset_names, job_id, status)

        # 벨 배지 업데이트
        if update_bell_badge:
            update_bell_badge()

        location_value = (
            "x_proxy" if "proxy" in status.lower() else "x_master" if "master" in status.lower() else status.lower()
        )
        scene_name = printable_assets[0] if printable_assets else ""
        asset_code = _notify_tree_completion(scene_name, location_value, job_id)

        # NOTE: X_PROXY/X_MASTER의 경우 전용 콜백에서 이미 ShotGrid 업데이트 완료
        # - X_PROXY: on_xproxy_job_started에서 sg_vtool_ftp_latest_date → sg_vtool_current_working_proxy_date
        # - X_MASTER: on_xmaster_copy_completed에서 sg_vtool_current_working_proxy_date → sg_vtool_current_working_date
        # 여기서 다시 호출하면 job_id로 덮어쓰게 되므로 스킵
        if location_value not in ("x_proxy", "x_master"):
            _sync_shotgun_fields(asset_code, location_value, job_id, status_list=location_value)

        # ShotGrid 업데이트 후 UI 갱신
        if asset_code:
            print(f"[DEBUG] ShotGrid 업데이트 완료, UI 갱신 시작: asset_code={asset_code}")
            for controller in tree_controllers:
                controller.refresh_asset_from_shotgrid(asset_code, shotgun_service)

        restore = bring_main_window_front()
        if settings_manager.shake_enabled:
            shake_window(window, on_finished=restore)

    def _process_ftp_file(file_name: str, timestamp: str):
        scene_name = _scene_basename(file_name)
        asset_code = _notify_tree_completion(scene_name, "ftp", timestamp, status_override="new", highlight_button=False, column_update=False)
        _sync_shotgun_fields(asset_code, "ftp", timestamp, status_list="new", ftp_latest_date=timestamp)

        # ShotGrid 업데이트 후 UI 갱신
        if asset_code:
            print(f"[DEBUG] FTP 업데이트 후 UI 갱신: asset_code={asset_code}")
            for controller in tree_controllers:
                controller.refresh_asset_from_shotgrid(asset_code, shotgun_service)

    def on_ftp_update(files: list, timestamp: str):
        """FTP 파일 업데이트 알림 처리"""
        title = f"FTP 파일 업데이트"
        printable_files = [_scene_basename(f["name"]) for f in files]
        file_list = ", ".join([name for name in printable_files[:5] if name])
        if len(printable_files) > 5:
            file_list += f" 외 {len(printable_files) - 5}개"

        message = f"업데이트 시간: {timestamp}\n파일: {file_list}"
        notification_manager.add_notification(title, message, "info")
        print(f"✓ FTP 업데이트 알림 추가: {len(files)}개 파일")

        # Google Chat 알림 전송
        google_chat.send_ftp_update(printable_files, timestamp)

        if update_bell_badge:
            update_bell_badge()

        restore = bring_main_window_front()

        # 윈도우 흔들기 (설정에 따라)
        if settings_manager.shake_enabled:
            shake_window(window, on_finished=restore)
        for file_entry in files:
            _process_ftp_file(file_entry.get("name", ""), timestamp)

    def on_shotgun_status_updated(entity_type: str, entity_id: int, entity_name: str, old_value: str, new_value: str, assets: list, ftp_date: str):
        """ShotGrid 상태 변경 알림 처리 (크론에서 FTP 복사 완료 시)"""
        print(f"\n{'='*60}")
        print(f"📡 ShotGrid 상태 변경 알림 수신")

        # 크론에서 보낸 다중 에셋 알림
        if assets:
            print(f"  FTP 날짜: {ftp_date}")
            print(f"  에셋 수: {len(assets)}개")
            print(f"  상태: → {new_value}")
            print(f"  에셋 목록: {', '.join(assets[:5])}{'...' if len(assets) > 5 else ''}")
        else:
            print(f"  Entity: {entity_type} - {entity_name}")
            print(f"  Status: {old_value} → {new_value}")
        print(f"{'='*60}")

        # new 상태면 각 에셋의 current_location을 ftp로 변경
        if new_value == "new" and shotgun_service:
            asset_list = assets if assets else [entity_name]

            for scene_desc in asset_list:
                try:
                    # scene_description으로 ShotGrid Asset 조회하여 asset_code 획득
                    sg = shotgun_service.session()
                    sg_asset = sg.find_one(
                        "Asset",
                        [["sg_asset_scene_description", "is", scene_desc]],
                        ["id", "code"]
                    )

                    if sg_asset:
                        asset_code = sg_asset.get("code")
                        # asset_code로 ShotGrid 업데이트
                        shotgun_service.update_asset_vtool_fields(
                            asset_code=asset_code,
                            status_list="new",
                            location_value="ftp"
                        )
                        print(f"  ✓ {asset_code} ({scene_desc}): sg_vtool_current_location → 'ftp'")
                    else:
                        print(f"  ⚠ scene_description '{scene_desc}'에 해당하는 Asset을 찾을 수 없음")
                except Exception as e:
                    print(f"  ⚠ ShotGrid 업데이트 실패 ({scene_desc}): {e}")

                # UI TreeView의 status와 date 컬럼 업데이트 (scene_description으로 검색)
                for controller in tree_controllers:
                    controller.update_asset_status_by_scene_desc(scene_desc, "new", ftp_date)

        # 알림 추가
        if assets:
            title = f"[FTP 입고] {len(assets)}개 에셋"
            # 에셋 이름 목록 생성 (최대 5개 표시)
            asset_list = ", ".join(assets[:5])
            if len(assets) > 5:
                asset_list += f" 외 {len(assets) - 5}개"
            message = f"날짜: {ftp_date}\n상태: {new_value}\n에셋: {asset_list}"
        else:
            title = f"[FTP 입고] {entity_name}"
            message = f"상태: {new_value}"
        notification_manager.add_notification(title, message, "info")

        if update_bell_badge:
            update_bell_badge()

        # 윈도우 흔들기 (설정에 따라)
        restore = bring_main_window_front()
        if settings_manager.shake_enabled:
            shake_window(window, on_finished=restore)

    # 시그널 연결
    ws_client.job_completed.connect(on_job_completed)
    ws_client.ftp_update.connect(on_ftp_update)
    ws_client.shotgun_status_updated.connect(on_shotgun_status_updated)
    # print("✓ WebSocket 시그널 핸들러 연결됨")

    # WebSocket 클라이언트 시작
    ws_client.start()
    # print("✓ WebSocket 클라이언트 시작됨")

    window.show()

    # 초기화 완료 메시지
    asset_count = len([d for d in TabDataManager.load_shotgrid_assets()])
    print(f"\n✓ Maya Texture Converter 시작 완료 ({asset_count}개 에셋)")

    # print("\n✓ Application started with clean MVC structure")
    # print("=" * 60)
    # print("Tab Data Summary:")
    # print(f"  Tab1 (Tractor):      {len(TabDataManager.TAB1_TRACTOR_DATA)} items")
    # print(f"  Tab2 (Folder Copy):  {len(TabDataManager.TAB2_FOLDER_COPY_DATA)} items")
    # print(f"  Tab3 (Server Copy):  {len(TabDataManager.TAB3_SERVER_COPY_DATA)} items")
    # print("=" * 60)

    sys.exit_code = app.exec()

    # 애플리케이션 종료 시 WebSocket 정리
    # print("\n[WebSocket] Stopping WebSocket client...")
    ws_client.stop()

    # 타임아웃 설정 (최대 2초 대기)
    if not ws_client.wait(2000):  # 2000ms = 2초
        # print("⚠ WebSocket 종료 타임아웃 - 강제 종료")
        ws_client.terminate()  # 강제 종료
    # else:
    #     print("✓ WebSocket 정상 종료")

    return sys.exit_code


if __name__ == "__main__":
    # 툴 실행 전 중복 프로세스 정리 (pkill 사용)
    print("\n" + "=" * 60)
    print("[Process Cleanup] Checking for duplicate processes...")
    print("=" * 60)

    import subprocess
    import time

    try:
        # 현재 프로세스 PID
        current_pid = os.getpid()
        print(f"Current PID: {current_pid}")

        # pkill로 기존 run_app.py 프로세스 정리 (현재 프로세스는 아직 grep 패턴에 안 잡힘)
        # 주의: 이 시점에서는 현재 프로세스가 막 시작되어 ps 출력에 안 보일 수 있음
        result = subprocess.run(
            ["pgrep", "-f", "python.*run_app.py"],
            capture_output=True,
            text=True
        )

        if result.stdout.strip():
            found_pids = result.stdout.strip().split('\n')
            duplicate_pids = [pid for pid in found_pids if int(pid) != current_pid]

            if duplicate_pids:
                print(f"✓ Found {len(duplicate_pids)} duplicate process(es): {', '.join(duplicate_pids)}")

                # 중복 프로세스만 kill
                for pid in duplicate_pids:
                    try:
                        subprocess.run(["kill", "-9", pid], check=False)
                        print(f"  - Killed PID: {pid}")
                    except Exception as e:
                        print(f"  - Failed to kill PID {pid}: {e}")

                time.sleep(1)
                print("✓ Process cleanup completed")
            else:
                print("✓ No duplicate processes (only current process)")
        else:
            print("✓ No run_app.py processes found")

    except Exception as e:
        print(f"⚠ Process cleanup warning: {e}")
        print("  Continuing with tool startup...")

    print("=" * 60 + "\n")

    # 툴 실행
    sys.exit(main())
