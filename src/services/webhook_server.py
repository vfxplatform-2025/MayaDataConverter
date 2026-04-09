#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Webhook Server for Tractor Job Notifications
Tractor Job 완료 알림을 받는 HTTP 서버 (Push 방식)
"""

import logging
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from PySide6.QtCore import QThread, Signal
from typing import Dict, Any

logger = logging.getLogger(__name__)


class WebhookRequestHandler(BaseHTTPRequestHandler):
    """Webhook 요청 핸들러"""

    def log_message(self, format, *args):
        """로깅 오버라이드 (기본 출력 방지)"""
        logger.debug(f"{self.address_string()} - {format % args}")

    def do_POST(self):
        """POST 요청 처리"""
        if self.path == '/notify':
            # Content-Length 읽기
            content_length = int(self.headers.get('Content-Length', 0))

            # Body 읽기
            body = self.rfile.read(content_length).decode('utf-8')

            try:
                # JSON 파싱
                data = json.loads(body)
                logger.info(f"✓ Webhook 수신: {data}")

                # 서버 인스턴스의 콜백 호출
                if hasattr(self.server, 'on_notification'):
                    self.server.on_notification(data)

                # 응답 전송
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                response = {'status': 'ok', 'message': 'Notification received'}
                self.wfile.write(json.dumps(response).encode('utf-8'))

            except json.JSONDecodeError as e:
                logger.error(f"✗ JSON 파싱 실패: {e}")
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                error = {'status': 'error', 'message': 'Invalid JSON'}
                self.wfile.write(json.dumps(error).encode('utf-8'))

        elif self.path == '/ping':
            # Health check
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'pong')

        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        """GET 요청 처리 (Health check)"""
        if self.path == '/ping' or self.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'Webhook Server Running')
        else:
            self.send_response(404)
            self.end_headers()


class WebhookServer(QThread):
    """
    Tractor Job 완료 알림을 받는 Webhook 서버 (QThread)

    Signals:
        job_completed: Job 완료 시 (job_id, status, data)
        job_failed: Job 실패 시 (job_id, error_msg, data)
        notification_received: 모든 알림 수신 시 (data)
    """

    job_completed = Signal(str, str, dict)  # (job_id, status, data)
    job_failed = Signal(str, str, dict)     # (job_id, error_msg, data)
    notification_received = Signal(dict)    # (data)

    def __init__(self, host: str = "0.0.0.0", port: int = 8888):
        """
        Args:
            host: 바인딩할 IP 주소 (0.0.0.0 = 모든 인터페이스)
            port: 포트 번호 (기본 8888)
        """
        super().__init__()
        self.host = host
        self.port = port
        self._running = False
        self.server = None

    def run(self):
        """HTTP 서버 시작 (QThread 메인 루프)"""
        try:
            # HTTP 서버 생성
            self.server = HTTPServer((self.host, self.port), WebhookRequestHandler)

            # 콜백 등록
            self.server.on_notification = self._handle_notification

            self._running = True
            logger.info(f"✓ Webhook 서버 시작: http://{self.host}:{self.port}")

            # 서버 실행 (blocking)
            while self._running:
                self.server.handle_request()  # 한 번에 하나씩 처리

            logger.info("Webhook 서버 종료")

        except OSError as e:
            if e.errno == 98:  # Address already in use
                logger.error(f"✗ 포트 {self.port}가 이미 사용 중입니다.")
            else:
                logger.error(f"✗ Webhook 서버 오류: {e}")
        except Exception as e:
            logger.error(f"✗ Webhook 서버 예외: {e}")
            import traceback
            traceback.print_exc()
        finally:
            if self.server:
                self.server.server_close()

    def _handle_notification(self, data: Dict[str, Any]):
        """
        Webhook 알림 처리

        Expected data format:
        {
            "job_id": "12345",
            "status": "completed",  # completed, failed
            "message": "Job finished successfully",
            "assets": ["bg001", "bg002"],
            "timestamp": "2025-11-19 14:30:00"
        }
        """
        logger.info(f"알림 처리: {data}")

        # 모든 알림 Signal 발생
        self.notification_received.emit(data)

        # Job ID 추출
        job_id = data.get('job_id', 'unknown')
        status = data.get('status', 'unknown')

        # 상태별 Signal 발생
        if status == 'completed':
            self.job_completed.emit(job_id, status, data)
        elif status == 'failed':
            error_msg = data.get('message', 'Unknown error')
            self.job_failed.emit(job_id, error_msg, data)

    def stop(self):
        """서버 중지"""
        logger.info("Webhook 서버 중지 요청")
        self._running = False

        # 더미 요청 전송해서 handle_request() 블로킹 해제
        try:
            import urllib.request
            urllib.request.urlopen(f'http://localhost:{self.port}/ping', timeout=1)
        except:
            pass

    def get_url(self) -> str:
        """Webhook URL 반환"""
        import socket
        # 로컬 IP 주소 가져오기
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        return f"http://{local_ip}:{self.port}/notify"


# ----------------------------------------------------------
# 간단한 사용 예시
# ----------------------------------------------------------
def start_webhook_server(
    port: int = 8888,
    on_completed=None,
    on_failed=None
) -> WebhookServer:
    """
    간단한 Webhook 서버 시작 헬퍼 함수

    Args:
        port: 포트 번호
        on_completed: 완료 시 콜백 (job_id, status, data)
        on_failed: 실패 시 콜백 (job_id, error_msg, data)

    Returns:
        WebhookServer: 서버 인스턴스

    Example:
        def handle_completed(job_id, status, data):
            print(f"Job {job_id} 완료!")

        server = start_webhook_server(
            port=8888,
            on_completed=handle_completed
        )
        server.start()

        print(f"Webhook URL: {server.get_url()}")
    """
    server = WebhookServer(host="0.0.0.0", port=port)

    if on_completed:
        server.job_completed.connect(on_completed)

    if on_failed:
        server.job_failed.connect(on_failed)

    return server
