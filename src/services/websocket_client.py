#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WebSocket Client
FastAPI 서버와 실시간 통신 (Job 완료 알림 수신)

사용 예제:
    # MainWindow에서
    ws_client = WebSocketClient()
    ws_client.job_completed.connect(on_job_completed)
    ws_client.start()
"""

from PySide6.QtCore import QThread, Signal
import asyncio
import logging

logger = logging.getLogger(__name__)

# websockets 라이브러리 임포트
try:
    import websockets
except ImportError:
    logger.error("websockets 라이브러리가 필요합니다: pip install websockets")
    websockets = None


class WebSocketClient(QThread):
    """
    FastAPI WebSocket 클라이언트 (간단 버전)

    Signals:
        job_completed: Job 완료 알림 (job_id, status, assets)
        connected: 연결됨
        disconnected: 연결 끊김
    """

    job_completed = Signal(str, str, list, str, str)  # (job_id, status, assets, submitted_by, tool_name)
    ftp_update = Signal(list, str)  # (files, timestamp)
    shotgun_status_updated = Signal(str, int, str, str, str, list, str)  # (entity_type, entity_id, entity_name, old_value, new_value, assets, ftp_date)
    connected = Signal()
    disconnected = Signal()

    def __init__(self, user_id: str = "chulho", tool_name: str = "MayaConverter", url: str = "ws://192.168.10.7:8002/ws/tool"):
        """
        Args:
            user_id: 사용자 ID (메시지 필터링용)
            tool_name: 툴 이름 ("MayaConverter", "RenderTool" 등)
            url: FastAPI WebSocket 주소 (내부 IP)
        """
        super().__init__()
        self.user_id = user_id
        self.tool_name = tool_name
        self.url = url  # 브로드캐스트 방식: 단일 엔드포인트
        self._running = False
        self._ws = None  # 현재 WebSocket 연결 저장
        self._selected_assets = set()  # 체크박스 선택된 에셋 목록 (asset_code)

    def run(self):
        """WebSocket 연결 시작"""
        if not websockets:
            logger.error("websockets 라이브러리가 없습니다.")
            return

        self._running = True
        asyncio.run(self._connect())

    async def _connect(self):
        """WebSocket 연결 루프"""
        while self._running:
            try:
                logger.info(f"WebSocket 연결: {self.url}")

                async with websockets.connect(self.url) as ws:
                    self._ws = ws  # WebSocket 연결 참조 저장
                    logger.info("✓ WebSocket 연결 성공")
                    self.connected.emit()

                    # 메시지 수신
                    async for message in ws:
                        if not self._running:
                            break

                        # JSON 파싱
                        import json
                        data = json.loads(message)

                        # 메시지 타입별 처리
                        msg_type = data.get("type")

                        if msg_type == "job_completed":
                            # Job 완료 알림 (브로드캐스트 필터링)
                            job_id = data.get("job_id")
                            status = data.get("status")
                            assets = data.get("assets", [])
                            submitted_by = data.get("submitted_by", "unknown")
                            tool_name = data.get("tool_name", "Unknown")

                            # 메시지의 에셋 이름 추출 (파일명에서 추출)
                            from pathlib import Path
                            asset_names = [Path(asset).stem for asset in assets]

                            # 클라이언트 측 필터링
                            should_notify = False
                            notify_reason = ""

                            # 1. 전체 브로드캐스트 (all)
                            if submitted_by == "all":
                                should_notify = True
                                notify_reason = "전체 알림"

                            # 2. 선택된 에셋 매칭 (Tool 이름만 확인, 사용자 무시)
                            elif self._selected_assets and any(asset_name in self._selected_assets for asset_name in asset_names):
                                if tool_name == self.tool_name:
                                    should_notify = True
                                    matched_assets = [a for a in asset_names if a in self._selected_assets]
                                    notify_reason = f"선택된 에셋 매칭 ({', '.join(matched_assets)})"

                            # 3. 제출자 본인 (Tool + User 매칭)
                            elif submitted_by == self.user_id and tool_name == self.tool_name:
                                should_notify = True
                                notify_reason = f"제출자 본인"

                            # 알림 발송 또는 필터링
                            if should_notify:
                                logger.info(f"✓ [{tool_name}] Job {job_id} 완료 알림 수신 ({notify_reason})")
                                self.job_completed.emit(job_id, status, assets, submitted_by, tool_name)
                            else:
                                logger.debug(f"⊘ Job {job_id} 필터링됨 (submitted_by={submitted_by}, tool={tool_name}, assets={asset_names})")

                        elif msg_type == "ftp_update":
                            # FTP 파일 업데이트 알림
                            files = data.get("files", [])
                            timestamp = data.get("timestamp")

                            logger.info(f"✓ FTP 업데이트 알림 수신: {len(files)}개 파일")
                            self.ftp_update.emit(files, timestamp)

                        elif msg_type == "shotgun_status":
                            # ShotGrid Asset 상태 변경 알림 (크론에서 FTP 복사 완료 시)
                            entity_type = data.get("entity_type", "Asset")
                            entity_id = data.get("entity_id")
                            entity_name = data.get("entity_name", "")
                            old_value = data.get("old_value", "")
                            new_value = data.get("new_value", "")
                            assets = data.get("assets", [])
                            ftp_date = data.get("ftp_date", "")

                            if assets:
                                logger.info(f"✓ ShotGrid 상태 업데이트: {len(assets)}개 에셋 → {new_value} (FTP: {ftp_date})")
                            else:
                                logger.info(f"✓ ShotGrid 상태 업데이트: {entity_type} {entity_name} ({old_value} → {new_value})")
                            self.shotgun_status_updated.emit(entity_type, entity_id, entity_name, old_value, new_value, assets, ftp_date)

            except Exception as e:
                logger.warning(f"WebSocket 연결 끊김: {e}. 5초 후 재연결...")
                self.disconnected.emit()
                await asyncio.sleep(5)  # 5초 후 재연결

        logger.info("WebSocket 클라이언트 종료")

    def update_selected_assets(self, asset_codes: list):
        """
        체크박스로 선택된 에셋 목록 업데이트

        Args:
            asset_codes: 선택된 에셋 코드 리스트
        """
        self._selected_assets = set(asset_codes)
        logger.debug(f"선택된 에셋 목록 업데이트: {len(self._selected_assets)}개 ({', '.join(list(self._selected_assets)[:5])}...)")

    def stop(self):
        """WebSocket 종료"""
        logger.info("WebSocket 클라이언트 중지")
        self._running = False

        # WebSocket 연결 강제 종료
        if self._ws:
            try:
                # asyncio loop가 실행 중이면 close 예약
                import asyncio
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.run_coroutine_threadsafe(self._ws.close(), loop)
                logger.info("✓ WebSocket 연결 강제 종료")
            except Exception as e:
                logger.warning(f"WebSocket 종료 중 오류 (무시): {e}")
