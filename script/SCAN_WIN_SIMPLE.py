#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Windows 드라이브 경로 스캔 (X:/Y:/Z:)
PyCharm → Maya 직접 전송 전용 (함수 없이 직접 실행)
"""
import maya.cmds as cmds
import maya.mel as mel

TARGET_DRIVES = ["X:", "Y:", "Z:"]

print("=" * 80)
print("   🔍 Maya Scene Path Scan - Windows Drives (X:/Y:/Z:) Only")
print("=" * 80)

results = []

# File 노드 스캔
for n in cmds.ls(type="file"):
    try:
        if cmds.objExists(f"{n}.fileTextureName"):
            p = cmds.getAttr(f"{n}.fileTextureName")
            if p:
                results.append(("fileNode", n, p))
    except:
        pass

# Reference 파일 스캔
for ref in cmds.file(q=True, r=True):
    results.append(("reference", ref, ref))

# V-Ray 노드 스캔
vray_nodes = ["VRayMesh", "VRayProxy", "VRayVolumeGrid", "VRaySettingsNode", "VRayLightIES", "VRayScene"]
for t in vray_nodes:
    for n in cmds.ls(type=t):
        for a in ["fileName", "filePath", "sceneFile", "inFile", "cache_path"]:
            try:
                if cmds.objExists(f"{n}.{a}"):
                    p = cmds.getAttr(f"{n}.{a}")
                    if p:
                        results.append(("vray", n, p))
            except:
                pass

# XGen Interactive Groom
for n in cmds.ls(type="xgmDescription"):
    for a in ["xpdPath", "groomFile", "mapsDir", "mapsPath"]:
        try:
            if cmds.objExists(f"{n}.{a}"):
                p = cmds.getAttr(f"{n}.{a}")
                if p:
                    results.append(("xgen_interactive", n, p))
        except:
            pass

# XGen Legacy
try:
    xg_files = mel.eval("xgInfo -file;")
    if xg_files:
        for f in xg_files:
            results.append(("xgen_legacy", "xgen", f))
except:
    pass

# Arnold 노드 스캔
for n in cmds.ls(type="aiStandIn") + cmds.ls(type="aiImage"):
    for a in ["dso", "filename", "fileTextureName", "texture"]:
        try:
            if cmds.objExists(f"{n}.{a}"):
                p = cmds.getAttr(f"{n}.{a}")
                if p:
                    results.append(("arnold", n, p))
        except:
            pass

# Alembic 노드 스캔
for n in cmds.ls(type="AlembicNode"):
    try:
        if cmds.objExists(f"{n}.abc_File"):
            p = cmds.getAttr(f"{n}.abc_File")
            if p:
                results.append(("alembic", n, p))
    except:
        pass

# CacheFile 노드 스캔
for n in cmds.ls(type="cacheFile"):
    try:
        if cmds.objExists(f"{n}.cachePath"):
            p = cmds.getAttr(f"{n}.cachePath")
            if p:
                results.append(("cacheFile", n, p))
    except:
        pass

# Windows 드라이브만 필터링
filtered = []
for typ, node, path in results:
    if isinstance(path, str) and any(path.upper().startswith(d) for d in TARGET_DRIVES):
        filtered.append((typ, node, path))

# 출력
for typ, node, path in filtered:
    print(f"[{typ}]  {node:<30} -->  {path}")

print("=" * 80)
print(f"총 {len(filtered)} 개의 Windows 드라이브 경로 출력됨")
print("=" * 80)
