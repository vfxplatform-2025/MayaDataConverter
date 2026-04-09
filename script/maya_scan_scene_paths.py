#!/usr/bin/env mayapy
# -*- coding: utf-8 -*-
"""
Maya Scene Path Scanner - Standalone Mode
렌더팜에서 Maya 씬 파일의 경로를 스캔하고 JSON으로 저장
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path

# ======================================================================
#  Maya Standalone 초기화
# ======================================================================
try:
    import maya.standalone
    maya.standalone.initialize()
    print("✓ Maya Standalone 초기화 완료")
except Exception as e:
    print(f"❌ Maya Standalone 초기화 실패: {e}")
    sys.exit(1)

import maya.cmds as cmds
import maya.mel as mel

# ======================================================================
#  플러그인 로드 (Standalone 모드용)
# ======================================================================
def load_plugins():
    """Maya Standalone 모드에서 필요한 플러그인들을 로드"""
    plugins = [
        "vrayformaya",  # V-Ray
        "xgenToolkit",  # XGen
        # "mtoa",         # Arnold - 로드하지 않음, 노드 삭제로 처리
        "AbcImport",    # Alembic
        "AbcExport",
    ]

    for plugin in plugins:
        try:
            if not cmds.pluginInfo(plugin, query=True, loaded=True):
                cmds.loadPlugin(plugin, quiet=True)
                print(f"✓ Plugin loaded: {plugin}")
        except Exception as e:
            print(f"⚠ Plugin load failed (ignored): {plugin} - {e}")

# 플러그인 로드 실행
load_plugins()


# ======================================================================
#  Arnold 노드 삭제
# ======================================================================
def delete_arnold_nodes():
    """Arnold 관련 노드들을 모두 삭제"""
    arnold_node_types = [
        "aiStandIn",
        "aiImage",
        "aiSkyDomeLight",
        "aiAreaLight",
        "aiPhotometricLight",
        "aiMeshLight",
        "aiVolume",
        "aiOptions",
        "aiAOV",
        "aiAOVDriver",
        "aiAOVFilter",
        "aiNoise",
        "aiStandardSurface",
        "aiUtility",
        "aiFlat",
        "aiToon",
        "aiHair",
        "aiShadowMatte",
        "aiRaySwitch",
        "aiUserDataColor",
        "aiUserDataFloat",
        "aiUserDataInt",
        "aiUserDataString",
        "aiMotionVector",
        "aiNormalGeometry",
        "aiWireframe",
        "aiFacingRatio",
    ]

    deleted_count = 0
    print("\n🗑️  Arnold 노드 삭제 중...")

    for node_type in arnold_node_types:
        try:
            nodes = cmds.ls(type=node_type) or []
            for node in nodes:
                try:
                    cmds.delete(node)
                    print(f"  ✓ Deleted: {node_type} - {node}")
                    deleted_count += 1
                except Exception as e:
                    print(f"  ⚠ Failed to delete: {node} - {e}")
        except Exception as e:
            # 노드 타입이 존재하지 않을 수 있음 (플러그인 미로드)
            pass

    # ai* 로 시작하는 shading nodes도 삭제
    try:
        all_nodes = cmds.ls()
        for node in all_nodes:
            if node.startswith("ai") and cmds.objExists(node):
                node_type = cmds.nodeType(node)
                if node_type.startswith("ai"):
                    try:
                        cmds.delete(node)
                        print(f"  ✓ Deleted: {node_type} - {node}")
                        deleted_count += 1
                    except:
                        pass
    except:
        pass

    print(f"✓ Arnold 노드 {deleted_count}개 삭제 완료\n")

# ======================================================================
#  scan_paths()
# ======================================================================
def scan_paths(mode="win", lowercase=True, project=None, fix_xgen=True):
    print(">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>")

    # ----------------------------------------------------------
    # 프로젝트 환경변수 체크
    # ----------------------------------------------------------
    if project:
        env_show = os.environ.get("SHOW", "").upper()
        if env_show != project.upper():
            print(f"scan_paths: SHOW={env_show}, required={project.upper()} → 스킵됨")
            return

    # ----------------------------------------------------------
    # 커스텀 매핑 설정
    # ----------------------------------------------------------
    CUSTOM_MAPPINGS = [
        ("X:", "/show/TPM2/X_proxy"),
        ("Y:", "/show/TPM2/Y_proxy"),
        ("Z:", "/show/TPM2/Z_proxy"),
        ("X:/p46_tpmovie//master", "/show/TPM2/X_proxy/p46_tpmovie/master"),
        ("Y:/p46_tpmovie//master", "/show/TPM2/Y_proxy/p46_tpmovie/master"),
        ("Z:/p46_tpmovie//master", "/show/TPM2/Z_proxy/p46_tpmovie/master"),
        ("/show/TPM2/X/p46_tpmovie", "/show/TPM2/X_proxy/p46_tpmovie"),
        ("/show/TPM2/Y/p46_tpmovie", "/show/TPM2/Y_proxy/p46_tpmovie"),
        ("/show/TPM2/Z/p46_tpmovie", "/show/TPM2/Z_proxy/p46_tpmovie"),
    ]

    TARGET_DRIVES = ["X:", "Y:", "Z:"]

    # ----------------------------------------------------------
    # 내부 유틸
    # ----------------------------------------------------------
    def get_file_attr(node, attr):
        try:
            if cmds.objExists(f"{node}.{attr}"):
                return cmds.getAttr(f"{node}.{attr}")
        except:
            pass
        return None

    # 🔥 주어진 매핑을 이용하여 경로 변환
    def convert_path_with_mappings(path, mappings):
        if not path:
            return path

        p = path.replace("\\", "/")

        while "//" in p:
            p = p.replace("//", "/")

        for source, dest in mappings:
            if p.upper().startswith(source.upper()):
                rest = p[len(source):]
                new_path = dest.rstrip("/") + "/" + rest.lstrip("/")
                return new_path.replace("//", "/")

        return p

    # ----------------------------------------------------------
    # 스캐너들
    # ----------------------------------------------------------
    def scan_file_nodes():
        out = []
        for n in cmds.ls(type="file"):
            p = get_file_attr(n, "fileTextureName")
            if p:
                out.append(("fileNode", n, p, "fileTextureName"))
        return out

    def scan_references():
        out = []
        for ref in cmds.file(q=True, r=True):
            out.append(("reference", ref, ref, None))
        return out

    # =====================================================================
    #  VRay 스캐너 (패치 완료)
    # =====================================================================
    def scan_vray():
        out = []

        vray_types = [
            "VRayMesh", "VRayProxy", "VRayProxyMesh", "VRayScene",
            "VRayVolumeGrid", "VRaySettingsNode", "VRayLightIES",
            "VRayMeshNode", "VRayProxyNode"
        ]

        attrs = [
            "fileName", "filePath", "sceneFile", "inFile", "in", "fn",
            "cache_path", "cachePath", "filepath", "source"
        ]

        for t in vray_types:
            for n in cmds.ls(type=t) or []:
                for a in attrs:
                    p = get_file_attr(n, a)
                    if not p:
                        continue

                    if isinstance(p, str) and any(p.upper().startswith(d) for d in TARGET_DRIVES):
                        new_path = convert_path_with_mappings(p, CUSTOM_MAPPINGS)
                        if new_path != p:
                            try:
                                cmds.setAttr(f"{n}.{a}", new_path, type="string")
                                print(f"[VRAY FIX] {n}.{a}: {p} → {new_path}")
                            except:
                                print(f"[VRAY FAIL] {n}.{a}: {p}")

                        out.append(("vray", n, new_path, a))
                    else:
                        out.append(("vray", n, p, a))

        return out

    # =====================================================================
    #  XGen 스캐너 (Classic XGen 전용 Rebuild 기능 추가)
    # =====================================================================
    def scan_xgen():
        out = []
        changed_palettes = {}        # {palette: set(descriptions)}
        changed_descriptions = {}    # {palette: set(descriptions)}

        palette_nodes = cmds.ls(type="xgmPalette") or []
        try:
            import xgenm as xg
        except:
            print("[WARN] XGen 모듈 import 실패")
            return out

        # ===========================
        # Palette 레벨 스캔
        # ===========================
        for palette in palette_nodes:
            attrs = ["xgDataPath", "xgProjectPath", "xgFileName", "xgBaseFile"]

            for a in attrs:
                try:
                    val = xg.getAttr(a, palette)
                    if not val:
                        continue

                    new = convert_path_with_mappings(val, CUSTOM_MAPPINGS)

                    if new != val:
                        xg.setAttr(a, new, palette)
                        print(f"[XGen FIX] {palette}.{a}: {val} → {new}")

                        if palette not in changed_palettes:
                            changed_palettes[palette] = set()

                    out.append(("xgen_palette", palette, new, a))

                except:
                    pass

            # ===========================
            # Description 레벨 스캔
            # ===========================
            try:
                descs = xg.descriptions(palette)
                for desc in descs:
                    attrs2 = ["customDir", "renderDir", "cacheFileName", "xgDataPath"]
                    for a in attrs2:
                        try:
                            val = xg.getAttr(a, palette, desc)
                            if not val:
                                continue

                            new = convert_path_with_mappings(val, CUSTOM_MAPPINGS)

                            if new != val:
                                xg.setAttr(a, new, palette, desc)
                                print(f"[XGen FIX] {palette}/{desc}.{a}: {val} → {new}")

                                if palette not in changed_descriptions:
                                    changed_descriptions[palette] = set()
                                changed_descriptions[palette].add(desc)

                            out.append(("xgen_description", f"{palette}/{desc}", new, a))

                        except:
                            pass

            except:
                pass

        # ===============================
        # Classic XGen: 경로 변경된 것만 rebuildDescription() 실행
        # ===============================
        print("\n=== 🔧 XGen Rebuild (경로 변경된 것만) ===")

        for palette, desc_list in changed_descriptions.items():
            for desc in desc_list:
                try:
                    xg.rebuildDescription(palette, desc)
                    print(f"[XGen REBUILD] {palette}/{desc}")
                except Exception as e:
                    print(f"[XGen REBUILD FAILED] {palette}/{desc}: {e}")

        # palette-level 변경만 존재하고 desc-level은 없는 경우
        for palette in changed_palettes.keys():
            if palette not in changed_descriptions:
                try:
                    descs = xg.descriptions(palette)
                    for desc in descs:
                        xg.rebuildDescription(palette, desc)
                    print(f"[XGen REBUILD] {palette} (ALL descriptions)")
                except:
                    pass

        return out

    def scan_arnold():
        out = []
        attrs = ["dso", "filename", "fileTextureName", "texture"]
        for n in cmds.ls(type="aiStandIn") + cmds.ls(type="aiImage"):
            for a in attrs:
                p = get_file_attr(n, a)
                if p:
                    out.append(("arnold", n, p, a))
        return out

    def scan_cache():
        out = []
        for n in cmds.ls(type="AlembicNode"):
            p = get_file_attr(n, "abc_File")
            if p:
                out.append(("alembic", n, p, "abc_File"))

        for n in cmds.ls(type="cacheFile"):
            p = get_file_attr(n, "cachePath")
            if p:
                out.append(("cacheFile", n, p, "cachePath"))

        return out

    # ----------------------------------------------------------
    # 전체 스캔
    # ----------------------------------------------------------
    all_data = []
    all_data.extend(scan_file_nodes())
    all_data.extend(scan_references())
    all_data.extend(scan_vray())
    all_data.extend(scan_xgen())        # ★ 패치된 XGen 스캐너 적용
    all_data.extend(scan_arnold())
    all_data.extend(scan_cache())

    # ----------------------------------------------------------
    # Win-drive 필터
    # ----------------------------------------------------------
    def is_win_path(path):
        return isinstance(path, str) and any(path.upper().startswith(d) for d in TARGET_DRIVES)

    if mode == "win":
        filtered = [d for d in all_data if is_win_path(d[2])]
        title = "Win-drive Only (X/Y/Z)"
    elif mode == "lin":
        filtered = [d for d in all_data if not is_win_path(d[2])]
        title = "LIN Only (Exclude X/Y/Z)"
    else:
        filtered = all_data
        title = "All Paths"

    print("="*80)
    print(f" 🔍 Maya Scene Path Scan - {title}")
    print("="*80)

    for typ, node, path, attr in filtered:
        print(f"[{typ}] {node:<30} --> {path}")

    print("="*80)
    print(f"총 {len(filtered)} 개 경로")
    print("="*80)

    # ----------------------------------------------------------
    # 🔥 Uppercase EXT Auto-Fix — ★ all_data 전체 대상 ★
    # ----------------------------------------------------------
    print("\n=== 🔥 Uppercase EXT Auto-Fix (전체 경로 기반) ===")

    def is_upper_ext(path):
        if not isinstance(path, str):
            return False
        _, ext = os.path.splitext(path)
        return ext and ext != ext.lower()

    upper_fix_count = 0

    for typ, node, path, attr in all_data:
        if not attr:
            continue

        if is_upper_ext(path):
            base, ext = os.path.splitext(path)
            new_path = base + ext.lower()

            try:
                cmds.setAttr(f"{node}.{attr}", new_path, type="string")
                print(f"[FIXED] {node}.{attr}: {path} → {new_path}")
                upper_fix_count += 1
            except:
                print(f"[FAILED] {node}.{attr}: {path}")

    print(f"=== 대문자 확장자 {upper_fix_count}개 변환 완료 ===\n")

    # ----------------------------------------------------------
    # 기존 lowercase 전체 변환 기능 (filtered 기준)
    # ----------------------------------------------------------
    if lowercase and mode == "win":
        print("\n=== 🔧 Converting ALL extensions to lowercase (Win-drive only) ===")
        updated = 0

        for typ, node, path, attr in filtered:
            if not attr:
                continue

            base, ext = os.path.splitext(path)
            if not ext:
                continue

            new = base + ext.lower()

            if new != path:
                try:
                    cmds.setAttr(f"{node}.{attr}", new, type="string")
                    print(f"[UPDATED] {node}.{attr}: {path} → {new}")
                    updated += 1
                except:
                    print(f"[FAILED] {node}.{attr}: {path}")

        print(f"=== DONE: {updated}개 소문자 변환 ===\n")

    # ----------------------------------------------------------
    # 🔄 경로 변경 후 재스캔 (변경된 경로 확인)
    # ----------------------------------------------------------
    print("\n" + "="*80)
    print("🔄 경로 변경 확인을 위한 재스캔...")
    print("="*80)

    # 다시 전체 스캔
    all_data_after = []
    all_data_after.extend(scan_file_nodes())
    all_data_after.extend(scan_references())
    all_data_after.extend(scan_vray())
    all_data_after.extend(scan_xgen())
    all_data_after.extend(scan_arnold())
    all_data_after.extend(scan_cache())

    # 필터 적용
    if mode == "win":
        filtered_after = [d for d in all_data_after if is_win_path(d[2])]
        title = "Win-drive Only (X/Y/Z)"
    elif mode == "lin":
        filtered_after = [d for d in all_data_after if not is_win_path(d[2])]
        title = "LIN Only (Exclude X/Y/Z)"
    else:
        filtered_after = all_data_after
        title = "All Paths"

    print("="*80)
    print(f" ✅ 재스캔 결과 - {title}")
    print("="*80)

    for typ, node, path, attr in filtered_after:
        print(f"[{typ}] {node:<30} --> {path}")

    print("="*80)
    print(f"총 {len(filtered_after)} 개 경로 (변경 후)")
    print("="*80)

    # 대문자 확장자 재확인
    upper_count = 0
    for typ, node, path, attr in filtered_after:
        if isinstance(path, str):
            _, ext = os.path.splitext(path)
            if ext and ext != ext.lower():
                upper_count += 1
                print(f"⚠ 대문자 확장자 남아있음: {path}")

    if upper_count > 0:
        print(f"\n⚠ 경고: {upper_count}개 대문자 확장자가 아직 남아있습니다!")
    else:
        print(f"\n✓ 모든 확장자가 소문자로 변환되었습니다!")

    # ----------------------------------------------------------
    # 결과 반환 (JSON 저장용) - 재스캔 결과 반환
    # ----------------------------------------------------------
    return filtered_after


# ======================================================================
#  Main Execution Block
# ======================================================================
if __name__ == "__main__":
    try:
        # ============================================
        # 1. Command-line Arguments
        # ============================================
        if len(sys.argv) < 2:
            print("❌ Usage: mayapy maya_scan_scene_paths.py <scene_file> [mode] [project]")
            print("   mode: 'win' (default), 'lin', 'all'")
            print("   project: 'TPM2' 등 (optional)")
            sys.exit(1)

        scene_file_path = sys.argv[1]
        mode = sys.argv[2] if len(sys.argv) > 2 else "win"
        project = sys.argv[3] if len(sys.argv) > 3 else None

        if not os.path.exists(scene_file_path):
            print(f"❌ 씬 파일을 찾을 수 없습니다: {scene_file_path}")
            sys.exit(1)

        print("=" * 80)
        print(f"🔍 Maya Scene Path Scanner - Standalone Mode")
        print("=" * 80)
        print(f"씬 파일: {scene_file_path}")
        print(f"모드: {mode}")
        print(f"프로젝트: {project or '(전체)'}")
        print("=" * 80)

        # ============================================
        # 2. Open Maya Scene
        # ============================================
        print(f"\n📂 Maya 씬 파일 열기: {scene_file_path}")
        try:
            cmds.file(scene_file_path, open=True, force=True)
            print("✓ 씬 파일 로드 완료")
        except Exception as e:
            print(f"❌ 씬 파일 열기 실패: {e}")
            print("\n상세 에러:")
            import traceback
            traceback.print_exc()
            raise

        # ============================================
        # 2-1. Delete Arnold Nodes
        # ============================================
        delete_arnold_nodes()

        # ============================================
        # 3. Scan Paths
        # ============================================
        print(f"\n🔍 경로 스캔 시작 (mode={mode})...")
        filtered_paths = scan_paths(mode=mode, lowercase=True, project=project, fix_xgen=True)

        # ============================================
        # 4. Save JSON Result
        # ============================================
        scene_basename = Path(scene_file_path).stem
        json_filename = f"{scene_basename}_scan_result.json"
        json_output_path = Path(scene_file_path).parent / json_filename

        json_data = {
            "scan_info": {
                "scene_file": scene_file_path,
                "scan_mode": mode,
                "project": project,
                "scan_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "total_paths": len(filtered_paths)
            },
            "paths": [
                {
                    "type": typ,
                    "node": node,
                    "path": path,
                    "attr": attr
                }
                for typ, node, path, attr in filtered_paths
            ]
        }

        with open(json_output_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)

        print(f"\n✓ JSON 저장 완료: {json_output_path}")
        print(f"  총 {len(filtered_paths)}개 경로 저장됨")

        # ============================================
        # 5. Save Maya Scene
        # ============================================
        print(f"\n💾 Maya 씬 파일 저장 중...")
        if scene_file_path.endswith('.ma'):
            cmds.file(save=True, type='mayaAscii')
        else:
            cmds.file(save=True, type='mayaBinary')
        print("✓ 씬 파일 저장 완료")

        # ============================================
        # 6. Success
        # ============================================
        print("\n" + "=" * 80)
        print("✅ Maya Scene Path Scan 완료!")
        print("=" * 80)

    except Exception as e:
        print("\n" + "=" * 80)
        print(f"❌ 에러 발생: {e}")
        print("=" * 80)
        import traceback
        traceback.print_exc()
        sys.exit(1)

    finally:
        # ============================================
        # 7. Maya Standalone 종료
        # ============================================
        try:
            maya.standalone.uninitialize()
            print("\n✓ Maya Standalone 종료 완료")
        except:
            pass

