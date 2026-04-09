#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Create Red Box in Maya
"""
import socket

def create_red_box(port=7002):
    """Create a red box in running Maya"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect(('localhost', port))
    
    # Create cube and assign red shader
    command = """
import maya.cmds as cmds
cube = cmds.polyCube(name='red_box', width=2, height=2, depth=2)[0]
shader = cmds.shadingNode('lambert', asShader=True, name='red_shader')
cmds.setAttr(shader + '.color', 1, 0, 0, type='double3')
sg = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name='red_shaderSG')
cmds.connectAttr(shader + '.outColor', sg + '.surfaceShader')
cmds.sets(cube, edit=True, forceElement=sg)
cmds.select(cube)
'OK: Created red box'
"""
    
    sock.sendall(command.encode('utf-8') + b'\n')
    sock.settimeout(2.0)
    
    try:
        result = sock.recv(4096)
        print(result.decode('utf-8').strip('\x00\n'))
    except socket.timeout:
        print("Command sent (timeout)")
    
    sock.close()

if __name__ == '__main__':
    create_red_box()
