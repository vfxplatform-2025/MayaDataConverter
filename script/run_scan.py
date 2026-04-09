#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PyCharm에서 Maya로 전송하면 자동 실행되는 스캔 스크립트

사용법:
    1. PyCharm에서 이 파일 선택
    2. External Tools → Send to Maya
    3. 자동으로 scan_scene_paths 실행됨
"""

import sys

# 모듈 경로 추가
script_path = '/storage/.NAS5/core/TD/users/chulho/project/TPM2/MayaDataConverter/script'
if script_path not in sys.path:
    sys.path.insert(0, script_path)

# 기존 모듈 제거 (항상 최신 버전 로드)
if 'scan_scene_paths' in sys.modules:
    del sys.modules['scan_scene_paths']

# 모듈 import
import scan_scene_paths

# 자동 실행
print("\n" + "=" * 80)
print("🔍 Maya Scene Path Scanner")
print("=" * 80 + "\n")

# 모든 경로 스캔
print("\n▼ ALL PATHS ▼\n")
scan_scene_paths.print_results(mode="all")

# Windows 드라이브만 스캔
print("\n" + "=" * 80)
print("\n▼ WINDOWS DRIVES (X:/Y:/Z:) ONLY ▼\n")
scan_scene_paths.print_results(mode="win")

# Linux 경로만 스캔
print("\n" + "=" * 80)
print("\n▼ LINUX PATHS (Exclude X/Y/Z) ▼\n")
scan_scene_paths.print_results(mode="lin")

print("\n" + "=" * 80)
print("✓✓✓ 스캔 완료!")
print("=" * 80 + "\n")
