#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Windows 드라이브 경로 스캔 (X:/Y:/Z:)
PyCharm → Maya 직접 전송 전용
"""
import maya.cmds as cmds
import maya.mel as mel

TARGET_DRIVES = ["X:", "Y:", "Z:"]
all_results = []

print("=" * 80)
print("   🔍 Maya Scene Path Scan - Windows Drives (X:/Y:/Z:) Only")
print("=" * 80)

# File 노드 스캔
file_nodes = cmds.ls(type="file") or []
for file_node in file_nodes:
    try:
        if cmds.objExists(file_node + ".fileTextureName"):
            file_path = cmds.getAttr(file_node + ".fileTextureName")
            if file_path and isinstance(file_path, str):
                if any(file_path.upper().startswith(drive) for drive in TARGET_DRIVES):
                    print(f"[fileNode]  {file_node:<30} -->  {file_path}")
                    all_results.append(("fileNode", file_node, file_path))
    except:
        pass

# Reference 파일 스캔
try:
    refs = cmds.file(q=True, r=True) or []
    for ref_path in refs:
        if ref_path and isinstance(ref_path, str):
            if any(ref_path.upper().startswith(drive) for drive in TARGET_DRIVES):
                print(f"[reference]  {ref_path:<30} -->  {ref_path}")
                all_results.append(("reference", ref_path, ref_path))
except:
    pass

# V-Ray 노드 스캔
vray_types = ["VRayMesh", "VRayProxy", "VRayVolumeGrid", "VRaySettingsNode", "VRayLightIES", "VRayScene"]
vray_attrs = ["fileName", "filePath", "sceneFile", "inFile", "cache_path"]

for vray_type in vray_types:
    vray_nodes = cmds.ls(type=vray_type) or []
    for vray_node in vray_nodes:
        for vray_attr in vray_attrs:
            try:
                attr_full = vray_node + "." + vray_attr
                if cmds.objExists(attr_full):
                    vray_path = cmds.getAttr(attr_full)
                    if vray_path and isinstance(vray_path, str):
                        if any(vray_path.upper().startswith(drive) for drive in TARGET_DRIVES):
                            print(f"[vray]  {vray_node:<30} -->  {vray_path}")
                            all_results.append(("vray", vray_node, vray_path))
            except:
                pass

# Arnold 노드 스캔
arnold_standins = cmds.ls(type="aiStandIn") or []
arnold_images = cmds.ls(type="aiImage") or []
arnold_nodes = arnold_standins + arnold_images
arnold_attrs = ["dso", "filename", "fileTextureName", "texture"]

for arnold_node in arnold_nodes:
    for arnold_attr in arnold_attrs:
        try:
            attr_full = arnold_node + "." + arnold_attr
            if cmds.objExists(attr_full):
                arnold_path = cmds.getAttr(attr_full)
                if arnold_path and isinstance(arnold_path, str):
                    if any(arnold_path.upper().startswith(drive) for drive in TARGET_DRIVES):
                        print(f"[arnold]  {arnold_node:<30} -->  {arnold_path}")
                        all_results.append(("arnold", arnold_node, arnold_path))
        except:
            pass

# Alembic 노드 스캔
alembic_nodes = cmds.ls(type="AlembicNode") or []
for alembic_node in alembic_nodes:
    try:
        attr_full = alembic_node + ".abc_File"
        if cmds.objExists(attr_full):
            alembic_path = cmds.getAttr(attr_full)
            if alembic_path and isinstance(alembic_path, str):
                if any(alembic_path.upper().startswith(drive) for drive in TARGET_DRIVES):
                    print(f"[alembic]  {alembic_node:<30} -->  {alembic_path}")
                    all_results.append(("alembic", alembic_node, alembic_path))
    except:
        pass

# CacheFile 노드 스캔
cache_nodes = cmds.ls(type="cacheFile") or []
for cache_node in cache_nodes:
    try:
        attr_full = cache_node + ".cachePath"
        if cmds.objExists(attr_full):
            cache_path = cmds.getAttr(attr_full)
            if cache_path and isinstance(cache_path, str):
                if any(cache_path.upper().startswith(drive) for drive in TARGET_DRIVES):
                    print(f"[cacheFile]  {cache_node:<30} -->  {cache_path}")
                    all_results.append(("cacheFile", cache_node, cache_path))
    except:
        pass

print("=" * 80)
print("총 " + str(len(all_results)) + " 개의 Windows 드라이브 경로 출력됨")
print("=" * 80)
