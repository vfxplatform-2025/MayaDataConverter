#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Maya Scene Scan Runner (Standalone)
Tractor에서 실행되는 Maya 씬 파일 스캔 스크립트

Usage:
    mayapy run_scan_scene.py /path/to/scene.mb
"""

import sys
import os


def main(scene_file):
    """
    Maya Standalone 모드로 씬 스캔 실행

    Args:
        scene_file: Maya 씬 파일 경로
    """
    import maya.standalone
    import maya.cmds as cmds

    print("=" * 80)
    print("   🔍 Maya Scene Path Scanner (Tractor Job)")
    print("=" * 80)
    print(f"Scene File: {scene_file}")
    print(f"Exists: {os.path.exists(scene_file)}")
    print("=" * 80)

    # 1. Maya Standalone 초기화
    print("\n[1] Maya Standalone 초기화...")
    maya.standalone.initialize()
    print("✓ Standalone 초기화 완료")

    try:
        # 2. 씬 파일 열기
        print(f"\n[2] 씬 파일 열기: {scene_file}")
        cmds.file(scene_file, open=True, force=True, ignoreVersion=True)
        print("✓ 씬 파일 열기 완료")

        # 3. scan_scene_paths 모듈 임포트
        print("\n[3] scan_scene_paths 모듈 임포트...")
        script_dir = '/storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/script'
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)

        import scan_scene_paths
        print("✓ 모듈 임포트 완료")

        # 4. 전체 경로 스캔
        print("\n[4] 씬 경로 스캔 중...")
        all_data = scan_scene_paths.scan_all()
        print(f"✓ 총 {len(all_data)} 개의 경로 발견")

        # 5. 결과 출력
        print("\n[5] 스캔 결과:")
        print("-" * 80)

        # Windows 드라이브 경로 (X:/Y:/Z:)
        win_paths = scan_scene_paths.filter_win_drives(all_data)
        if win_paths:
            print(f"\n⚠️  Windows 드라이브 경로 발견: {len(win_paths)}개")
            for typ, node, path in win_paths:
                print(f"   [{typ}] {node:<30} --> {path}")

        # Linux 경로
        lin_paths = scan_scene_paths.filter_lin_paths(all_data)
        if lin_paths:
            print(f"\n✓ Linux 경로: {len(lin_paths)}개")
            # 처음 5개만 출력 (너무 많으면 로그 길어짐)
            for typ, node, path in lin_paths[:5]:
                print(f"   [{typ}] {node:<30} --> {path}")
            if len(lin_paths) > 5:
                print(f"   ... 외 {len(lin_paths) - 5}개")

        print("-" * 80)

        # 6. 통계 출력
        print("\n[6] 통계:")
        print(f"   전체 경로: {len(all_data)}")
        print(f"   Windows 드라이브 (X:/Y:/Z:): {len(win_paths)}")
        print(f"   Linux 경로: {len(lin_paths)}")

        if win_paths:
            print("\n⚠️  경고: Windows 드라이브 경로가 존재합니다!")
            print("   이 씬은 경로 변환이 필요할 수 있습니다.")
        else:
            print("\n✓ 모든 경로가 Linux 형식입니다.")

        print("\n" + "=" * 80)
        print("   ✓ 씬 스캔 완료")
        print("=" * 80)

        return 0

    except Exception as e:
        print(f"\n✗ 에러 발생: {e}")
        import traceback
        traceback.print_exc()
        return 1

    finally:
        # 7. Maya Standalone 종료
        print("\n[7] Maya Standalone 종료...")
        maya.standalone.uninitialize()
        print("✓ Standalone 종료 완료")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: mayapy run_scan_scene.py /path/to/scene.mb")
        sys.exit(1)

    scene_file = sys.argv[1]

    if not os.path.exists(scene_file):
        print(f"✗ 씬 파일을 찾을 수 없습니다: {scene_file}")
        sys.exit(1)

    exit_code = main(scene_file)
    sys.exit(exit_code)
