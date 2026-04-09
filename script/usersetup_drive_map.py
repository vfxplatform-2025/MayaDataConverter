import maya.cmds as cmds
import maya.utils as utils
#import smash_json_export

#def unloadArnold():
#    if cmds.pluginInfo('mtoa', query=True, loaded=True):
#        cmds.unloadPlugin('mtoa.so')

#def setupArnoldAutoUnload():
#    cmds.scriptJob(event=["NewSceneOpened", unloadArnold], protected=True)
#    cmds.scriptJob(event=["SceneOpened", unloadArnold], protected=True)

#utils.executeDeferred(setupArnoldAutoUnload)

#cmds.scriptJob(event=["SceneSaved", smash_json_export.main], protected=True)


######## Drive Mapping ##########
import maya.cmds as cmds
import maya.OpenMaya as om


def setup_tpm2_drive_map(*args):
    """씬 파일이 열릴 때 TPM2 경로 기반으로 dirmap을 자동 설정."""

    # 1) 현재 씬 경로
    scene_path = cmds.file(q=True, sn=True)
    if not scene_path:
        return

    # 2) 기준 루트들
    proxy_root_1 = "/show/TPM2/X_proxy"
    proxy_root_2 = "/show/TPM2/assets"     # ← 추가된 proxy 조건
    real_root    = "/show/TPM2/X"

    print("[TPM2] Scene Path:", scene_path)

    # ----------------------------------------------------------
    # 3) Proxy 씬 조건 Asset
    # ----------------------------------------------------------
    if ( scene_path.startswith(proxy_root_1) or  scene_path.startswith(proxy_root_2) ):

        cmds.dirmap(m=("X:", "/show/TPM2/X_proxy"))
        cmds.dirmap(m=("Y:", "/show/TPM2/Y_proxy"))
        cmds.dirmap(m=("Z:", "/show/TPM2/Z_proxy"))
        cmds.dirmap(m=("X:/p46_tpmovie//master", "/show/TPM2/X_proxy/p46_tpmovie/master"))

        cmds.dirmap(m=("/show/TPM2/X", "/show/TPM2/X_proxy"))
        cmds.dirmap(m=("/show/TPM2/Y", "/show/TPM2/Y_proxy"))
        cmds.dirmap(m=("/show/TPM2/Z", "/show/TPM2/Z_proxy"))

        print("[TPM2] Proxy 기반 dirmap 적용 완료")
        print("drive mapping OK!!")
        return

    # ----------------------------------------------------------
    # 4) Real 씬 조건 Shot
    # ----------------------------------------------------------
    if scene_path.startswith(real_root) or scene_path.startswith("/show/TPM2/seq"):

        cmds.dirmap(m=("X:", "/show/TPM2/X"))
        cmds.dirmap(m=("Y:", "/show/TPM2/Y"))
        cmds.dirmap(m=("Z:", "/show/TPM2/Z"))
        cmds.dirmap(m=("X:/p46_tpmovie//master", "/show/TPM2/X/p46_tpmovie/master"))

        cmds.dirmap(m=("/show/TPM2/X_proxy", "/show/TPM2/X"))
        cmds.dirmap(m=("/show/TPM2/Y_proxy", "/show/TPM2/Y"))
        cmds.dirmap(m=("/show/TPM2/Z_proxy", "/show/TPM2/Z"))

        print("[TPM2] Real 기반 dirmap 적용 완료")
        print("drive mapping OK!!")
        return

    # ----------------------------------------------------------
    # 5) TPM2가 아닌 다른 쇼이면 스킵
    # ----------------------------------------------------------
    print("[TPM2] TPM2 프로젝트 경로가 아니므로 dirmap 적용하지 않음.")


def register_tpm2_dirmap_callback():
    """씬 오픈 이벤트에 dirmap 세팅 함수를 연결."""
    try:
        om.MSceneMessage.addCallback(
            om.MSceneMessage.kAfterOpen,
            setup_tpm2_drive_map
        )
        print("[TPM2] 씬 오픈 이벤트 콜백 등록 완료")
    except Exception as e:
        print("[TPM2] 콜백 등록 실패:", e)


# Maya 시작 시 콜백 등록
register_tpm2_dirmap_callback()
