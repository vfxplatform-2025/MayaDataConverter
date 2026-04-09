#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tractor Job Submission Service
Maya Standalone 스크립트를 Tractor 렌더팜에 제출
"""

import os
import sys
import socket
import logging
from pathlib import Path
from typing import List, Optional, Dict
from datetime import datetime

logger = logging.getLogger(__name__)

# Tractor Python API 경로
TRACTOR_PYTHON_API = "/core/Linux/APPZ/renderFarm/tractor/pixar/tractor_python3"
TRACTOR_SPOOL = "/core/Linux/APPZ/renderFarm/tractor/Tractor-2.4/bin/tractor-spool"

# Tractor Engine
TRACTOR_ENGINE_HOST = "192.168.10.11"
TRACTOR_ENGINE_PORT = 80


class TractorJobSubmitter:
    """
    Tractor Job 제출 클래스
    Maya Standalone 스크립트를 렌더팜에 제출하고 Job ID를 반환
    """

    def __init__(
        self,
        user: str = None,
        project: str = "TPM2",
        engine_host: str = TRACTOR_ENGINE_HOST,
        engine_port: int = TRACTOR_ENGINE_PORT
    ):
        """
        Args:
            user: Tractor 사용자명 (None이면 hostname에서 자동 감지)
            project: 프로젝트 이름
            engine_host: Tractor Engine 주소
            engine_port: Tractor Engine 포트
        """
        self.user = user or socket.gethostname()
        self.project = project
        self.engine_host = engine_host
        self.engine_port = engine_port

        # Tractor Python API 임포트
        self._import_tractor_api()

    def _import_tractor_api(self):
        """Tractor Python API 임포트 (rez-env에서 제공하는 tractor 우선 사용)"""
        try:
            # 1. rez-env에서 제공하는 tractor 모듈 사용 시도 (우선순위)
            import tractor.api.author as author
            self.author = author
            logger.info("✓ Tractor Author API 로드 성공 (rez-env)")
        except ImportError:
            # 2. rez-env가 아닌 경우, 하드코딩된 경로에서 시도
            if TRACTOR_PYTHON_API not in sys.path:
                sys.path.append(TRACTOR_PYTHON_API)

            try:
                import tractor.api.author as author
                self.author = author
                logger.info("✓ Tractor Author API 로드 성공 (manual path)")
            except ImportError as e:
                logger.error(f"✗ Tractor Author API 로드 실패: {e}")
                logger.error(f"   rez-env에 tractor 패키지를 추가하거나, 경로를 확인하세요.")
                self.author = None

    def submit_maya_scan_job(
        self,
        scene_files: List[str],
        scan_mode: str = "win",
        priority: int = 100,
        service: str = "LIT64_Vray",
        envkey: List[str] = None,
        custom_env: Dict[str, str] = None,
        scene_date_map: Dict[str, str] = None,
        print_alf: bool = False,
        dry_run: bool = True
    ) -> Optional[str]:
        """
        Maya 씬 파일 경로 스캔 Job 제출

        Args:
            scene_files: Maya 씬 파일 경로 리스트
            scan_mode: 스캔 모드 ('win', 'lin', 'all')
            priority: Job 우선순위 (0~999)
            service: Service key ('All', 'maya', 'LinuxRender' 등)
            envkey: Tractor envkey 리스트 (기본값: ['maya2025'])
            custom_env: 커스텀 환경 변수 딕셔너리 (예: {'x_proxy': 'True'})
            scene_date_map: 씬 파일별 FTP 날짜 매핑 딕셔너리 (예: {scene_file: '251107'})
            print_alf: True이면 Alf 스크립트를 터미널에 출력 (기본값: False)
            dry_run: True이면 실제 제출하지 않고 명령어만 출력 (기본값: True)

        Returns:
            str: Tractor Job ID (제출 성공 시) 또는 None
        """
        if not self.author:
            logger.error("Tractor Author API를 사용할 수 없습니다.")
            return None

        if not scene_files:
            logger.warning("스캔할 씬 파일이 없습니다.")
            return None

        try:
            # Tractor Engine 설정
            self.author.setEngineClientParam(
                hostname=self.engine_host,
                port=self.engine_port,
                user=self.user
            )

            # envkey 설정 (기본값: maya2025만)
            if envkey is None:
                envkey = ['maya2025']

            # Job 생성
            job = self.author.Job()

            # Job title 생성 (첫 번째 파일 이름 + 추가 파일 개수, 확장자 제외)
            first_file = Path(scene_files[0]).stem  # 파일명만 (확장자 제외)
            if len(scene_files) == 1:
                job.title = f"[{self.project}] {first_file}"
            else:
                additional_count = len(scene_files) - 1
                job.title = f"[{self.project}] {first_file} 외 {additional_count}개"

            job.priority = priority
            job.service = service
            job.envkey = envkey
            job.metadata = f"user={self.user} project={self.project} mode={scan_mode}"

            # Main Task 생성
            main_task = job.newTask(title=f"Scan {len(scene_files)} Maya scenes")

            # 각 씬 파일마다 Task 생성
            for scene_file in scene_files:
                scene_basename = Path(scene_file).stem
                task = self.author.Task(title=f"Scan: {scene_basename}")

                # FTP 날짜 가져오기 (없으면 현재 날짜 사용)
                from datetime import datetime
                date_ftp = "unknown"
                if scene_date_map and scene_file in scene_date_map:
                    date_ftp = scene_date_map[scene_file]
                else:
                    # 매핑이 없으면 현재 날짜 사용 (YYMMDD)
                    date_ftp = datetime.now().strftime("%y%m%d")

                # Maya Standalone 실행 Command (wrapper script 사용)
                cmd = self.author.Command()
                cmd.argv = [
                    str(Path(__file__).parent.parent.parent / "script" / "mayaStandaloneBatch.sh"),
                    scene_file,
                    scan_mode,
                    self.project,
                    self.user,    # 사용자 이름 전달 (알림용)
                    date_ftp      # FTP 날짜 전달 (job_id용)
                ]
                cmd.service = service

                # Command 레벨 envkey 설정 (각 환경 변수를 별도 블록으로)
                cmd_envkey = envkey.copy() if envkey else []
                if custom_env:
                    # 각 환경 변수를 별도의 envkey로 추가
                    # 예: {'x_proxy': 'True', 'SHOW': 'TPM2'} → ['x_proxy=True', 'SHOW=TPM2']
                    for key, value in custom_env.items():
                        cmd_envkey.append(f'{key}={value}')
                if cmd_envkey:
                    cmd.envkey = cmd_envkey

                task.addCommand(cmd)
                main_task.addChild(task)

            # Alf 파일 저장
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            alf_filename = f"{self.project}_maya_scan_{timestamp}.alf"
            alf_path = f"/show/{self.project}/tmp/alfscript/{alf_filename}"

            # 디렉토리 생성 (없으면)
            os.makedirs(os.path.dirname(alf_path), exist_ok=True)

            # Alf 스크립트 생성
            alf_script = job.asTcl()

            with open(alf_path, 'w') as f:
                f.write(alf_script)

            logger.info(f"✓ Alf 파일 저장: {alf_path}")

            # ============================================
            # Alf 스크립트 출력 (print_alf=True인 경우)
            # ============================================
            if print_alf:
                print("\n" + "=" * 80)
                print("🎬 Tractor Alf Script")
                print("=" * 80)
                print(alf_script)
                print("=" * 80 + "\n")

            # ============================================
            # Dry Run 모드 (명령어만 출력, 실제 제출 안함)
            # ============================================
            if dry_run:
                print("\n" + "=" * 80)
                print("📋 Tractor Job 제출 명령어 (DRY RUN - 실제 제출 안함)")
                print("=" * 80)
                submit_cmd = (
                    f'unset PYTHONHOME && unset PYTHONPATH && '
                    f'{TRACTOR_SPOOL} '
                    f'--engine="{self.engine_host}:{self.engine_port}" '
                    f'--user="{self.user}" '
                    f'{alf_path}'
                )
                print(f"\n실행 명령어:\n{submit_cmd}\n")
                print("=" * 80)
                print("⚠️  실제로 제출하려면 dry_run=False로 설정하세요.")
                print("=" * 80 + "\n")

                logger.info(f"✓ DRY RUN 완료 - Alf 파일: {alf_path}")
                return "DRY_RUN"

            # ============================================
            # 실제 Tractor 제출 (dry_run=False인 경우만)
            # ============================================
            # Tractor에 제출
            job_id = self._spool_job(alf_path)

            if job_id:
                logger.info(f"✓ Tractor Job 제출 완료: {job_id}")
                logger.info(f"  Title: {job.title}")
                logger.info(f"  Priority: {priority}")
                logger.info(f"  Service: {service}")
                logger.info(f"  Tasks: {len(scene_files)}")
            else:
                logger.error("✗ Tractor Job 제출 실패")

            return job_id

        except Exception as e:
            logger.error(f"✗ Tractor Job 제출 중 오류: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _spool_job(self, alf_path: str) -> Optional[str]:
        """
        tractor-spool을 사용하여 Job 제출

        Args:
            alf_path: Alf 파일 경로

        Returns:
            str: Job ID 또는 None
        """
        try:
            # 환경 변수 초기화 + tractor-spool 실행
            cmd = (
                f'unset PYTHONHOME && unset PYTHONPATH && '
                f'{TRACTOR_SPOOL} '
                f'--engine="{self.engine_host}:{self.engine_port}" '
                f'--user="{self.user}" '
                f'{alf_path}'
            )

            # 명령어 출력 (미자막에 보이도록)
            print("\n" + "=" * 80)
            print("🚀 Tractor Job 제출 명령어")
            print("=" * 80)
            print(cmd)
            print("=" * 80 + "\n")

            logger.info(f"실행: {cmd}")

            # Job 제출
            import subprocess
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                # Job ID 추출 (tractor-spool 출력에서)
                output = result.stdout.strip()
                logger.info(f"tractor-spool 출력: {output}")

                # Job ID는 일반적으로 숫자로 반환됨
                if output.isdigit():
                    return output
                else:
                    # 출력에서 Job ID 파싱 시도 (jid=123 또는 jid: 123 형식)
                    import re
                    match = re.search(r'jid[=:]\s*(\d+)', output)
                    if match:
                        job_id = match.group(1)
                        logger.info(f"✓ Job ID 파싱 성공: {job_id}")
                        return job_id
                    else:
                        logger.warning(f"Job ID를 파싱할 수 없습니다: {output}")
                        return "submitted"  # 제출은 성공했지만 ID를 알 수 없음
            else:
                logger.error(f"tractor-spool 실행 실패: {result.stderr}")
                return None

        except Exception as e:
            logger.error(f"tractor-spool 실행 중 오류: {e}")
            return None


# ----------------------------------------------------------
# 헬퍼 함수
# ----------------------------------------------------------
def submit_maya_scan_job(
    scene_files: List[str],
    scan_mode: str = "win",
    priority: int = 100,
    user: str = None,
    project: str = "TPM2",
    envkey: List[str] = None,
    custom_env: Dict[str, str] = None,
    scene_date_map: Dict[str, str] = None,
    print_alf: bool = False,
    dry_run: bool = True
) -> Optional[str]:
    """
    Maya 씬 파일 스캔 Job 제출 헬퍼 함수

    Args:
        scene_files: Maya 씬 파일 경로 리스트
        scan_mode: 스캔 모드 ('win', 'lin', 'all')
        priority: Job 우선순위 (0~999)
        user: Tractor 사용자명 (None이면 hostname에서 자동 감지)
        project: 프로젝트 이름
        envkey: Tractor envkey 리스트 (기본값: ['maya2025'])
        custom_env: 커스텀 환경 변수 딕셔너리 (예: {'x_proxy': 'True'})
        scene_date_map: 씬 파일별 FTP 날짜 매핑 딕셔너리 (예: {scene_file: '251107'})
        print_alf: True이면 Alf 스크립트를 터미널에 출력 (기본값: False)
        dry_run: True이면 실제 제출하지 않고 명령어만 출력 (기본값: True)

    Returns:
        str: Tractor Job ID 또는 None

    Example:
        # DRY RUN (명령어만 출력)
        scene_files = [
            "/show/TPM2/scenes/kite_lgt_v01.ma",
            "/show/TPM2/scenes/romi_lgt_v01.ma"
        ]
        job_id = submit_maya_scan_job(scene_files, priority=150, print_alf=True, dry_run=True)

        # 실제 제출
        job_id = submit_maya_scan_job(scene_files, priority=150, dry_run=False)
        print(f"Job ID: {job_id}")

        # X_Proxy 작업 (x_proxy 환경 변수 + FTP 날짜 추가)
        scene_date_map = {
            "/show/TPM2/X_proxy/.../scene1.mb": "251107",
            "/show/TPM2/X_proxy/.../scene2.mb": "251107"
        }
        job_id = submit_maya_scan_job(
            scene_files,
            custom_env={'x_proxy': 'True'},
            scene_date_map=scene_date_map,
            dry_run=False
        )
    """
    submitter = TractorJobSubmitter(user=user, project=project)
    return submitter.submit_maya_scan_job(
        scene_files=scene_files,
        scan_mode=scan_mode,
        priority=priority,
        envkey=envkey,
        custom_env=custom_env,
        scene_date_map=scene_date_map,
        print_alf=print_alf,
        dry_run=dry_run
    )


# ----------------------------------------------------------
# 테스트 코드
# ----------------------------------------------------------
if __name__ == "__main__":
    # 로깅 설정
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s"
    )

    # 테스트: 씬 파일 1개 제출
    test_scene = "/show/TPM2/scenes/test_scene.ma"

    if not os.path.exists(test_scene):
        print(f"⚠ 테스트 씬 파일이 없습니다: {test_scene}")
        print("실제 씬 파일 경로로 변경하세요.")
        sys.exit(1)

    print("=" * 80)
    print("Tractor Job 제출 테스트 (DRY RUN)")
    print("=" * 80)

    # DRY RUN 모드로 테스트 (실제 제출 안함)
    job_id = submit_maya_scan_job(
        scene_files=[test_scene],
        scan_mode="win",
        priority=100,
        print_alf=True,  # Alf 스크립트 출력
        dry_run=True     # 실제 제출 안함
    )

    if job_id == "DRY_RUN":
        print(f"\n✓ DRY RUN 완료")
        print("=" * 80)
        print("⚠️  실제로 제출하려면:")
        print("   1. 위 코드에서 dry_run=False로 변경")
        print("   2. 또는 아래 명령어를 직접 실행")
        print("=" * 80)
    elif job_id:
        print(f"\n✓ Job 제출 성공: {job_id}")
        print(f"Tractor Dashboard: http://192.168.10.11:80/tv/#jid={job_id}")
    else:
        print("\n✗ Job 제출 실패")
        sys.exit(1)
