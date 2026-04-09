#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
List all texture file nodes in Maya scene
"""
import socket

def list_textures(port=7002):
    """List all file texture nodes"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect(('localhost', port))
    
    command = """
import maya.cmds as cmds
file_nodes = cmds.ls(type='file')
if file_nodes:
    result = []
    for node in file_nodes:
        path = cmds.getAttr(node + '.fileTextureName')
        result.append(f'{node}: {path}')
    '\\n'.join(result)
else:
    'No texture files found'
"""
    
    sock.sendall(command.encode('utf-8') + b'\n')
    sock.settimeout(2.0)
    
    try:
        result = sock.recv(8192)
        output = result.decode('utf-8').strip('\x00\n')
        print("=" * 70)
        print("Texture Files in Scene")
        print("=" * 70)
        print(output if output != 'None' else 'No textures found')
        print("=" * 70)
    except socket.timeout:
        print("Timeout - no response from Maya")
    
    sock.close()

if __name__ == '__main__':
    list_textures()
