#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Maya Texture Path Converter
Texture file path conversion: Windows → Linux

Usage:
    mayapy texture_ch.py /path/to/scene.ma
    mayapy texture_ch.py --dry-run /path/to/scene.ma
"""
import sys
import os
import re


def convert_path_win_to_linux(win_path):
    """Convert Windows path to Linux path"""
    if not win_path:
        return win_path
    
    if win_path.startswith('/'):
        return win_path
    
    path = win_path.replace('\\', '/')
    path = re.sub(r'^[A-Za-z]:', '', path)
    
    if path.startswith('//'):
        path = path[1:]
    
    if not path.startswith('/'):
        path = '/' + path
    
    return path


def scan_file_nodes(scene_file=None):
    """Scan all file nodes (textures) in Maya scene"""
    import maya.cmds as cmds
    
    if scene_file:
        print(f"Opening scene: {scene_file}")
        cmds.file(scene_file, open=True, force=True)
    
    file_nodes = cmds.ls(type='file')
    texture_list = []
    
    for node in file_nodes:
        try:
            file_path = cmds.getAttr(f'{node}.fileTextureName')
            
            if file_path:
                linux_path = convert_path_win_to_linux(file_path)
                
                texture_list.append({
                    'node': node,
                    'original': file_path,
                    'converted': linux_path,
                    'changed': file_path != linux_path
                })
        except Exception as e:
            print(f"Warning: Failed to process {node}: {e}")
    
    return texture_list


def apply_texture_conversion(texture_list, dry_run=False):
    """Apply texture path conversion"""
    import maya.cmds as cmds
    
    stats = {'total': len(texture_list), 'changed': 0, 'failed': 0}
    
    for item in texture_list:
        if not item['changed']:
            continue
        
        node = item['node']
        new_path = item['converted']
        
        print(f"  {node}")
        print(f"    Before: {item['original']}")
        print(f"    After:  {new_path}")
        
        if not dry_run:
            try:
                cmds.setAttr(f'{node}.fileTextureName', new_path, type='string')
                stats['changed'] += 1
                print(f"    OK Changed")
            except Exception as e:
                stats['failed'] += 1
                print(f"    X Failed: {e}")
        else:
            print(f"    (DRY RUN)")
    
    return stats


def main_standalone(scene_file, dry_run=False, save_as=None):
    """Standalone mode (mayapy execution)"""
    import maya.standalone
    import maya.cmds as cmds
    
    print("=" * 70)
    print("Maya Texture Path Converter (Standalone Mode)")
    print("=" * 70)
    
    print("\nInitializing Maya standalone...")
    maya.standalone.initialize()
    
    try:
        print(f"\nScanning textures in: {scene_file}")
        texture_list = scan_file_nodes(scene_file)
        
        print(f"\nFound {len(texture_list)} texture nodes")
        
        changed_items = [t for t in texture_list if t['changed']]
        
        if not changed_items:
            print("No textures need conversion")
            return 0
        
        print(f"\nTextures requiring conversion: {len(changed_items)}")
        print("-" * 70)
        
        stats = apply_texture_conversion(texture_list, dry_run=dry_run)
        
        print("-" * 70)
        print(f"\nConversion Summary:")
        print(f"  Total textures: {stats['total']}")
        print(f"  Changed: {stats['changed']}")
        print(f"  Failed: {stats['failed']}")
        
        if not dry_run and stats['changed'] > 0:
            output_file = save_as if save_as else scene_file
            
            print(f"\nSaving scene to: {output_file}")
            cmds.file(rename=output_file)
            cmds.file(save=True, type='mayaAscii' if output_file.endswith('.ma') else 'mayaBinary')
            print("OK Scene saved")
        
        print("=" * 70)
        print("Conversion Complete!")
        print("=" * 70)
        
        return 0
    
    except Exception as e:
        print(f"\nX Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    finally:
        maya.standalone.uninitialize()


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Convert Maya texture paths')
    parser.add_argument('scene_file', help='Maya scene file (.ma or .mb)')
    parser.add_argument('--dry-run', action='store_true', help='Show changes without applying')
    parser.add_argument('--save-as', help='Save to new file')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.scene_file):
        print(f"Error: Scene file not found: {args.scene_file}")
        sys.exit(1)
    
    exit_code = main_standalone(args.scene_file, args.dry_run, args.save_as)
    sys.exit(exit_code)
