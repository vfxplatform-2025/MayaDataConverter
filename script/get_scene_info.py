#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Get Maya Scene Information
현재 Maya 씬의 정보를 수집하는 스크립트
"""
import socket


def send_command(port, cmd):
    """Send command to Maya and get result"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect(('localhost', port))
    sock.sendall(cmd.encode('utf-8') + b'\n')
    sock.settimeout(1.0)
    try:
        result = sock.recv(4096)
        return result.decode('utf-8').strip('\x00\n')
    except socket.timeout:
        return None
    finally:
        sock.close()


def get_scene_info(port=7002):
    """Get scene information from running Maya"""
    print("=" * 70)
    print("Maya Scene Information")
    print("=" * 70)
    
    # Maya 버전
    result = send_command(port, "import maya.cmds as cmds; cmds.about(version=True)")
    print(f"\nMaya Version: {result}")
    
    # 현재 씬 파일
    result = send_command(port, "import maya.cmds as cmds; cmds.file(q=True, sn=True) or 'untitled'")
    print(f"Scene File: {result}")
    
    # Transform 노드 개수
    result = send_command(port, "import maya.cmds as cmds; len(cmds.ls(type='transform'))")
    print(f"Transform Nodes: {result}")
    
    # File 텍스처 노드 개수
    result = send_command(port, "import maya.cmds as cmds; len(cmds.ls(type='file'))")
    print(f"File Texture Nodes: {result}")
    
    # Reference 개수
    result = send_command(port, "import maya.cmds as cmds; len([r for r in cmds.ls(type='reference') if r != 'sharedReferenceNode'])")
    print(f"References: {result}")
    
    # 선택된 오브젝트
    result = send_command(port, "import maya.cmds as cmds; ','.join(cmds.ls(selection=True)) or 'None'")
    print(f"Selected Objects: {result}")
    
    print("=" * 70)


if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 7002
    get_scene_info(port)
