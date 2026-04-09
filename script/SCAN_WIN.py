#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Windows 드라이브 경로 스캔 (X:/Y:/Z:)
PyCharm → Maya 직접 전송 전용
"""

# scan_scene_paths.py의 모든 코드를 복사하되 마지막에 실행 코드 추가
import maya.cmds as cmds
import maya.mel as mel

TARGET_DRIVES = ["X:", "Y:", "Z:"]

def get_file_attr(node, attr):
    """노드의 파일 경로 속성 안전하게 가져오기"""
    try:
        if cmds.objExists(f"{node}.{attr}"):
            return cmds.getAttr(f"{node}.{attr}")
    except:
        pass
    return None

def scan_file_nodes():
    """File 노드 스캔 (Textures)"""
    results = []
    for n in cmds.ls(type="file"):
        p = get_file_attr(n, "fileTextureName")
        if p:
            results.append(("fileNode", n, p))
    return results

def scan_references():
    """Reference 파일 스캔"""
    results = []
    for ref in cmds.file(q=True, r=True):
        results.append(("reference", ref, ref))
    return results

def scan_vray():
    """V-Ray 관련 노드 스캔"""
    results = []
    vray_nodes = [
        "VRayMesh", "VRayProxy", "VRayVolumeGrid",
        "VRaySettingsNode", "VRayLightIES", "VRayScene"
    ]
    for t in vray_nodes:
        for n in cmds.ls(type=t):
            attrs = ["fileName", "filePath", "sceneFile", "inFile", "cache_path"]
            for a in attrs:
                p = get_file_attr(n, a)
                if p:
                    results.append(("vray", n, p))
    return results

def scan_xgen():
    """XGen 관련 경로 스캔"""
    results = []
    ig_nodes = cmds.ls(type="xgmDescription")
    for n in ig_nodes:
        attrs = ["xpdPath", "groomFile", "mapsDir", "mapsPath"]
        for a in attrs:
            p = get_file_attr(n, a)
            if p:
                results.append(("xgen_interactive", n, p))
    try:
        xg_files = mel.eval("xgInfo -file;")
        if xg_files:
            for f in xg_files:
                results.append(("xgen_legacy", "xgen", f))
    except:
        pass
    return results

def scan_arnold():
    """Arnold 관련 노드 스캔"""
    results = []
    arnold_nodes = cmds.ls(type="aiStandIn") + cmds.ls(type="aiImage")
    for n in arnold_nodes:
        attrs = ["dso", "filename", "fileTextureName", "texture"]
        for a in attrs:
            p = get_file_attr(n, a)
            if p:
                results.append(("arnold", n, p))
    return results

def scan_cache_system():
    """Cache 시스템 스캔 (Alembic, CacheFile)"""
    results = []
    for n in cmds.ls(type="AlembicNode"):
        p = get_file_attr(n, "abc_File")
        if p:
            results.append(("alembic", n, p))
    for n in cmds.ls(type="cacheFile"):
        p = get_file_attr(n, "cachePath")
        if p:
            results.append(("cacheFile", n, p))
    return results

def scan_all():
    """모든 경로 스캔"""
    results = []
    results.extend(scan_file_nodes())
    results.extend(scan_references())
    results.extend(scan_vray())
    results.extend(scan_xgen())
    results.extend(scan_arnold())
    results.extend(scan_cache_system())
    return results

def filter_win_drives(data, drives=TARGET_DRIVES):
    """X:/Y:/Z: 드라이브만 필터링"""
    filtered = []
    for typ, node, path in data:
        if isinstance(path, str) and any(path.upper().startswith(d) for d in drives):
            filtered.append((typ, node, path))
    return filtered

# ========================================
# 자동 실행 (Windows 드라이브만)
# ========================================
all_data = scan_all()
filtered = filter_win_drives(all_data)

print("=" * 80)
print("   🔍 Maya Scene Path Scan - Windows Drives (X:/Y:/Z:) Only")
print("=" * 80)

for typ, node, path in filtered:
    print(f"[{typ}]  {node:<30} -->  {path}")

print("=" * 80)
print(f"총 {len(filtered)} 개의 Windows 드라이브 경로 출력됨")
print("=" * 80)
