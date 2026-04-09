#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FTP 폴더 모니터링 스크립트
새 파일 업데이트 시 FastAPI Webhook 호출

사용법:
    python script/ftp_folder_monitor.py

백그라운드 실행:
    nohup python script/ftp_folder_monitor.py > /tmp/ftp_monitor.log 2>&1 &
"""

import os
import time
import logging
from pathlib import Path
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 설정
FTP_BASE_DIR = "/show/TPM2/management/data/ftp/X/p46_tpmovie"
FASTAPI_WEBHOOK_URL = "http://192.168.10.7:8001/webhook/ftp-update"
CHECK_INTERVAL = 60  # 60초마다 체크


class FTPFolderMonitor:
    """FTP 폴더 모니터링"""

    def __init__(self, base_dir: str, webhook_url: str):
        self.base_dir = Path(base_dir)
        self.webhook_url = webhook_url
        self.last_check_time = datetime.now()

    def get_new_files(self):
        """마지막 체크 이후 추가된 파일 찾기"""
        new_files = []

        # FTP 폴더 순회
        for date_dir in self.base_dir.glob("*"):  # 251103, 251104, ...
            if not date_dir.is_dir():
                continue

            for type_dir in date_dir.glob("*"):  # bg, cam, ch, pr
                if not type_dir.is_dir():
                    continue

                for mb_file in type_dir.glob("*.mb"):
                    # 수정 시간 확인
                    mtime = datetime.fromtimestamp(mb_file.stat().st_mtime)

                    if mtime > self.last_check_time:
                        asset_type = type_dir.name
                        asset_name = mb_file.stem
                        date_str = date_dir.name

                        new_files.append({
                            "asset": asset_name,
                            "type": asset_type,
                            "date": date_str,
                            "path": str(mb_file),
                            "mtime": mtime.isoformat()
                        })

        return new_files

    def send_webhook(self, files):
        """FastAPI에 Webhook 전송"""
        import subprocess
        import json

        payload = {
            "type": "ftp_update",
            "files": files,
            "timestamp": datetime.now().isoformat()
        }

        payload_json = json.dumps(payload)

        try:
            # curl 실행
            result = subprocess.run(
                [
                    "curl", "-X", "POST",
                    "-H", "Content-Type: application/json",
                    "-d", payload_json,
                    self.webhook_url
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                logger.info(f"✓ Webhook 전송 성공: {len(files)}개 파일")
            else:
                logger.error(f"✗ Webhook 전송 실패: {result.stderr}")

        except Exception as e:
            logger.error(f"✗ Webhook 전송 오류: {e}")

    def run(self):
        """모니터링 시작"""
        logger.info(f"FTP 폴더 모니터링 시작: {self.base_dir}")
        logger.info(f"Webhook URL: {self.webhook_url}")
        logger.info(f"체크 간격: {CHECK_INTERVAL}초")

        while True:
            try:
                # 새 파일 찾기
                new_files = self.get_new_files()

                if new_files:
                    logger.info(f"✓ 새 파일 {len(new_files)}개 발견")

                    for f in new_files:
                        logger.info(f"  - {f['date']}/{f['type']}/{f['asset']}.mb")

                    # Webhook 전송
                    self.send_webhook(new_files)

                # 마지막 체크 시간 업데이트
                self.last_check_time = datetime.now()

                # 대기
                time.sleep(CHECK_INTERVAL)

            except KeyboardInterrupt:
                logger.info("모니터링 중지 (Ctrl+C)")
                break

            except Exception as e:
                logger.error(f"✗ 모니터링 오류: {e}")
                time.sleep(CHECK_INTERVAL)


if __name__ == '__main__':
    monitor = FTPFolderMonitor(FTP_BASE_DIR, FASTAPI_WEBHOOK_URL)
    monitor.run()
