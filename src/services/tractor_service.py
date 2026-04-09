#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tractor Service
Tractor 렌더팜 Job 생성 및 제출 서비스
"""

import os
import sys
import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

# Tractor Python API 경로
TRACTOR_PYTHON_API = "/core/Linux/APPZ/renderFam/tractor/pixar/tractor_python3"
TRACTOR_SPOOL = "/core/Linux/APPZ/renderFam/tractor/pixar/Tractor-2.2/bin/tractor-spool"
TRACTOR_ENGINE = "192.168.10.11:80"


class TractorService:
    """Tractor 렌더팜 서비스"""

    def __init__(self, user: str = None, project: str = "TPM2"):
        """
        Args:
            user: Tractor 사용자 이름 (기본값: 현재 hostname)
            project: 프로젝트 이름
        """
        # user가 None이면 현재 hostname 사용
        if user is None:
            import socket
            user = socket.gethostname()

        self.user = user
        self.project = project
        self.engine_host = TRACTOR_ENGINE

        # Tractor Python API 임포트
        self._import_tractor_api()

    def _import_tractor_api(self):
        """Tractor Python API 임포트"""
        if TRACTOR_PYTHON_API not in sys.path:
            sys.path.append(TRACTOR_PYTHON_API)

        try:
            import tractor.api.author as author
            self.author = author
            logger.info("✓ Tractor Python API 로드 성공")
        except ImportError as e:
            logger.error(f"✗ Tractor Python API 로드 실패: {e}")
            self.author = None

    def create_copy_and_scan_job(
        self,
        asset_data: List[Dict],
        priority: int = 100,
        webhook_url: Optional[str] = None,
        print_alf: bool = False
    ) -> Optional[str]:
        """
        FTP → X_proxy 복사 및 씬 스캔 Job 생성

        Args:
            asset_data: Asset 정보 리스트
                [
                    {
                        'asset': 'bg001',
                        'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb',
                        'type': 'bg'  # bg, cam, ch, pr
                    },
                    ...
                ]
            priority: Job 우선순위 (0~999)
            webhook_url: Job 완료 시 알림을 받을 Webhook URL (선택사항)
                예: http://192.168.1.100:8888/notify
            print_alf: True이면 Alf 스크립트를 터미널에 출력 (기본값: False)

        Returns:
            Optional[str]: Alf 파일 경로 또는 None
        """
        if not self.author:
            logger.error("Tractor API를 사용할 수 없습니다.")
            return None

        if not asset_data:
            logger.warning("Asset 데이터가 비어있습니다.")
            return None

        try:
            # Engine 연결
            self.author.setEngineClientParam(
                hostname=self.engine_host.split(':')[0],
                port=int(self.engine_host.split(':')[1]),
                user=self.user,
                debug=True
            )

            # Job 생성
            job = self.author.Job()
            job.title = f"[{self.project}] FTP Copy & Scene Scan ({len(asset_data)} assets)"
            job.priority = priority
            job.service = "All"
            job.envkey = ['maya2025']
            job.projects = [self.project]

            # Main Task
            mainTask = job.newTask(title=f"Process {len(asset_data)} assets")

            # 각 Asset마다 Task 생성
            for asset in asset_data:
                asset_name = asset['asset']
                scene_path = asset['scene_path']
                asset_type = asset['type']

                # FTP 경로 → X_proxy 경로 변환
                # /show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb
                # → /show/TPM2/X_proxy/p46_tpmovie/master/bg/bg001.mb
                ftp_base = "/show/TPM2/management/data/ftp/X/p46_tpmovie"
                x_proxy_base = "/show/TPM2/X_proxy/p46_tpmovie/master"

                # 날짜 폴더 제거하고 타입/파일명만 추출
                # /show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb
                # → bg/bg001.mb
                relative_path = scene_path.replace(ftp_base, "").lstrip('/')
                parts = relative_path.split('/')
                if len(parts) >= 3:
                    # 251103/bg/bg001.mb → bg/bg001.mb
                    type_and_file = '/'.join(parts[1:])
                else:
                    type_and_file = relative_path

                dest_path = os.path.join(x_proxy_base, type_and_file)
                dest_dir = os.path.dirname(dest_path)

                # Asset Task 생성 (순차 실행)
                assetTask = self.author.Task(title=f"{asset_name}")
                assetTask.serialsubtasks = 1  # 순차 실행

                # Step 1: 복사 Task
                copyTask = self.author.Task(title=f"Copy {asset_name}")
                copyCmd = self.author.Command()
                copyCmd.argv = [
                    "/bin/bash", "-c",
                    f"mkdir -p {dest_dir} && cp -rf {os.path.dirname(scene_path)} {os.path.dirname(dest_dir)}"
                ]
                copyTask.addCommand(copyCmd)

                # Step 2: Scan Task (복사 Task의 하위에 위치)
                scanTask = self.author.Task(title=f"Scan {asset_name}")
                scanCmd = self.author.Command()
                scanCmd.argv = [
                    "/usr/bin/mayapy",
                    "script/run_scan_scene.py",
                    dest_path
                ]
                scanTask.addCommand(scanCmd)

                # Copy Task에 Scan Task를 하위로 추가 (Copy 완료 후 Scan 실행)
                copyTask.addChild(scanTask)

                # Asset Task에 Copy Task 추가
                assetTask.addChild(copyTask)
                mainTask.addChild(assetTask)

            # Cleanup Task 추가 (FastAPI Webhook)
            # FastAPI 서버 URL (회사 중앙 서버 - 내부 IP)
            fastapi_webhook_url = "http://192.168.10.7:8002/tractor-message"

            cleanupTask = self.author.Task(title="Notify Completion")
            cleanupCmd = self.author.Command()

            # Asset 이름 목록 생성
            asset_names = [asset['asset'] for asset in asset_data]

            # JSON payload 생성 (assets는 리스트로)
            import json
            assets_json = json.dumps(asset_names).replace('"', '\\"')

            # curl 명령 구성 (JSON body 방식)
            cleanupCmd.argv = [
                "/bin/bash", "-c",
                f"""
                curl -X POST '{fastapi_webhook_url}' \
                  -H 'Content-Type: application/json' \
                  -d '{{"job_id": "${{JOB_ID}}", "status": "completed", "assets": {assets_json}, "submitted_by": "{self.user}", "tool_name": "MayaConverter"}}' \
                || echo "Webhook notification failed"
                """
            ]
            cleanupTask.addCommand(cleanupCmd)
            mainTask.addChild(cleanupTask)

            logger.info(f"✓ FastAPI Webhook 추가: {fastapi_webhook_url}")

            # Alf 스크립트 생성
            alf_script = job.asTcl()

            # Alf 스크립트 출력 (요청된 경우)
            if print_alf:
                print("\n" + "=" * 80)
                print("🎬 Tractor Alf Script")
                print("=" * 80)
                print(alf_script)
                print("=" * 80 + "\n")

            # Alf 파일 저장
            alf_dir = "/show/TPM2/tmp/alfscript"
            os.makedirs(alf_dir, exist_ok=True)
            alf_path = os.path.join(alf_dir, f"ftp_copy_scan_{self.project}.alf")

            with open(alf_path, 'w') as f:
                f.write(alf_script)

            logger.info(f"✓ Alf 파일 생성: {alf_path}")
            return alf_path

        except Exception as e:
            logger.error(f"✗ Tractor Job 생성 실패: {e}")
            import traceback
            traceback.print_exc()
            return None

    def submit_job(self, alf_path: str) -> Optional[str]:
        """
        Tractor Job 제출

        Args:
            alf_path: Alf 파일 경로

        Returns:
            Optional[str]: Job ID (성공 시) 또는 None (실패 시)
        """
        if not os.path.exists(alf_path):
            logger.error(f"✗ Alf 파일을 찾을 수 없습니다: {alf_path}")
            return None

        try:
            import subprocess

            tractorspool = (
                "unset PYTHONHOME && unset PYTHONPATH && "
                f"{TRACTOR_SPOOL}"
            )

            cmd = (
                f'{tractorspool} '
                f'--engine="{self.engine_host}" '
                f'--user="{self.user}" '
                f'{alf_path}'
            )

            logger.info(f"Tractor Job 제출: {cmd}")

            # subprocess로 변경하여 출력 캡처
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                # tractor-spool 출력에서 Job ID 추출
                # 예: "jid=12345" 또는 "Job 12345 spooled"
                output = result.stdout.strip()
                logger.info(f"✓ Tractor Job 제출 성공: {output}")

                # Job ID 추출 시도
                job_id = None
                if "jid=" in output:
                    job_id = output.split("jid=")[1].split()[0]
                elif "Job" in output and "spooled" in output:
                    parts = output.split()
                    if len(parts) >= 2:
                        job_id = parts[1]

                if job_id:
                    logger.info(f"✓ Job ID: {job_id}")
                    return job_id
                else:
                    logger.warning(f"⚠ Job ID를 추출할 수 없습니다: {output}")
                    return "unknown"
            else:
                logger.error(f"✗ Tractor Job 제출 실패 (exit code: {result.returncode})")
                logger.error(f"stderr: {result.stderr}")
                return None

        except Exception as e:
            logger.error(f"✗ Tractor Job 제출 중 오류: {e}")
            import traceback
            traceback.print_exc()
            return None

    def create_and_submit_copy_scan_job(
        self,
        asset_data: List[Dict],
        priority: int = 100,
        webhook_url: Optional[str] = None,
        print_alf: bool = False
    ) -> Optional[str]:
        """
        FTP 복사 및 스캔 Job 생성 후 즉시 제출

        Args:
            asset_data: Asset 정보 리스트
            priority: Job 우선순위
            webhook_url: Job 완료 시 알림을 받을 Webhook URL (선택사항)
            print_alf: True이면 Alf 스크립트를 터미널에 출력 (기본값: False)

        Returns:
            Optional[str]: Job ID (성공 시) 또는 None (실패 시)
        """
        alf_path = self.create_copy_and_scan_job(asset_data, priority, webhook_url, print_alf)
        if not alf_path:
            return None

        return self.submit_job(alf_path)


# ----------------------------------------------------------
# 실행 예시
# ----------------------------------------------------------
if __name__ == "__main__":
    import sys
    import socket

    # 로깅 설정
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s"
    )

    print("=" * 80)
    print("🎬 Tractor Service - FTP Copy & Scene Scan Job 제출 예시")
    print("=" * 80)

    # TractorService 인스턴스 생성 (자동으로 hostname 사용)
    service = TractorService()
    print(f"\n✓ 현재 호스트: {service.user}")

    # ----------------------------------------------------------
    # 예시 1: 단일 Asset (Alf 스크립트 출력만)
    # ----------------------------------------------------------
    print("\n" + "=" * 80)
    print("📝 예시 1: 단일 Asset - Alf 스크립트 출력만 (제출 안함)")
    print("=" * 80)

    asset_data_single = [
        {
            'asset': 'bg001',
            'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb',
            'type': 'bg'
        }
    ]

    alf_path = service.create_copy_and_scan_job(
        asset_data=asset_data_single,
        priority=100,
        print_alf=True  # Alf 스크립트 출력
    )

    if alf_path:
        print(f"\n✓ Alf 파일 생성됨: {alf_path}")
        print("  (제출하지 않음 - 예시 1)")
    else:
        print("\n✗ Alf 파일 생성 실패")

    # ----------------------------------------------------------
    # 예시 2: 여러 Assets (Alf 출력 없이 생성만)
    # ----------------------------------------------------------
    print("\n" + "=" * 80)
    print("📝 예시 2: 여러 Assets - Alf 생성만 (출력 없음)")
    print("=" * 80)

    asset_data_multiple = [
        {
            'asset': 'bg001',
            'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg001.mb',
            'type': 'bg'
        },
        {
            'asset': 'ch001',
            'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251106/ch/ch001.mb',
            'type': 'ch'
        },
        {
            'asset': 'pr001',
            'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251119/pr/pr001.mb',
            'type': 'pr'
        }
    ]

    alf_path = service.create_copy_and_scan_job(
        asset_data=asset_data_multiple,
        priority=150,
        print_alf=False  # Alf 스크립트 출력 안함
    )

    if alf_path:
        print(f"\n✓ Alf 파일 생성됨: {alf_path}")
        print("  (제출하지 않음 - 예시 2)")
    else:
        print("\n✗ Alf 파일 생성 실패")

    # ----------------------------------------------------------
    # 예시 3: Asset 생성 후 즉시 제출 (실제 Job 제출)
    # ----------------------------------------------------------
    print("\n" + "=" * 80)
    print("📝 예시 3: Asset Job 생성 후 즉시 제출 (실제 Tractor 제출)")
    print("=" * 80)

    # 사용자 확인 프롬프트
    user_input = input("\n⚠️  실제로 Tractor에 Job을 제출하시겠습니까? (y/n): ").strip().lower()

    if user_input == 'y':
        asset_data_submit = [
            {
                'asset': 'cam001',
                'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/cam/cam001.mb',
                'type': 'cam'
            }
        ]

        job_id = service.create_and_submit_copy_scan_job(
            asset_data=asset_data_submit,
            priority=200,  # 높은 우선순위
            print_alf=True  # Alf 스크립트 출력
        )

        if job_id:
            print(f"\n✓ Tractor Job 제출 완료!")
            print(f"  Job ID: {job_id}")
            print(f"  Tractor Dashboard: http://192.168.10.11:80/tv/#jid={job_id}")
        else:
            print("\n✗ Tractor Job 제출 실패")
    else:
        print("\n⏭  Job 제출 취소됨 (사용자 요청)")

    # ----------------------------------------------------------
    # 예시 4: 수동으로 Alf 파일 생성 후 나중에 제출
    # ----------------------------------------------------------
    print("\n" + "=" * 80)
    print("📝 예시 4: Alf 파일 생성 후 나중에 수동 제출")
    print("=" * 80)

    asset_data_manual = [
        {
            'asset': 'bg002',
            'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251103/bg/bg002.mb',
            'type': 'bg'
        },
        {
            'asset': 'bg003',
            'scene_path': '/show/TPM2/management/data/ftp/X/p46_tpmovie/251106/bg/bg003.mb',
            'type': 'bg'
        }
    ]

    alf_path = service.create_copy_and_scan_job(
        asset_data=asset_data_manual,
        priority=50,  # 낮은 우선순위
        print_alf=False
    )

    if alf_path:
        print(f"\n✓ Alf 파일 생성됨: {alf_path}")
        print("\n나중에 수동으로 제출하려면:")
        print(f"  {TRACTOR_SPOOL} --engine=\"{service.engine_host}\" --user=\"{service.user}\" {alf_path}")
    else:
        print("\n✗ Alf 파일 생성 실패")

    print("\n" + "=" * 80)
    print("✓ 모든 예시 실행 완료")
    print("=" * 80)
