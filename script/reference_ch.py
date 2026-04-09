#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Maya Reference Path Converter
Reference file paths: Windows → Linux

Usage:
    mayapy reference_ch.py /path/to/scene.ma
"""
import sys
import os
import re


def convert_path(win_path):
    """Convert Windows path to Linux"""
    if not win_path or win_path.startswith('/'):
        return win_path
    path = win_path.replace('\\', '/')
    path = re.sub(r'^[A-Za-z]:', '', path)
    if path.startswith('//'):
        path = path[1:]
    if not path.startswith('/'):
        path = '/' + path
    return path


def scan_references():
    """Scan all reference nodes"""
    import maya.cmds as cmds
    
    refs = cmds.ls(type='reference')
    ref_list = []
    
    for ref in refs:
        if ref == 'sharedReferenceNode':
            continue
        
        try:
            ref_path = cmds.referenceQuery(ref, filename=True)
            linux_path = convert_path(ref_path)
            
            ref_list.append({
                'node': ref,
                'original': ref_path,
                'converted': linux_path,
                'changed': ref_path != linux_path
            })
        except Exception as e:
            print(f"Warning: {ref}: {e}")
    
    return ref_list


def apply_conversion(ref_list, dry_run=False):
    """Apply reference path conversion"""
    import maya.cmds as cmds
    
    stats = {'total': len(ref_list), 'changed': 0, 'failed': 0}
    
    for item in ref_list:
        if not item['changed']:
            continue
        
        print(f"  {item['node']}")
        print(f"    Before: {item['original']}")
        print(f"    After:  {item['converted']}")
        
        if not dry_run:
            try:
                cmds.file(item['converted'], loadReference=item['node'])
                stats['changed'] += 1
                print(f"    OK")
            except Exception as e:
                stats['failed'] += 1
                print(f"    X Failed: {e}")
    
    return stats


def main(scene_file, dry_run=False):
    """Main function"""
    import maya.standalone
    import maya.cmds as cmds
    
    print("=" * 70)
    print("Maya Reference Path Converter")
    print("=" * 70)
    
    maya.standalone.initialize()
    
    try:
        print(f"\nOpening: {scene_file}")
        cmds.file(scene_file, open=True, force=True)
        
        ref_list = scan_references()
        print(f"\nFound {len(ref_list)} references")
        
        changed = [r for r in ref_list if r['changed']]
        if not changed:
            print("No references need conversion")
            return 0
        
        print(f"References needing conversion: {len(changed)}\n")
        
        stats = apply_conversion(ref_list, dry_run)
        
        print(f"\nSummary:")
        print(f"  Total: {stats['total']}")
        print(f"  Changed: {stats['changed']}")
        print(f"  Failed: {stats['failed']}")
        
        if not dry_run and stats['changed'] > 0:
            print(f"\nSaving: {scene_file}")
            cmds.file(save=True)
            print("OK Saved")
        
        return 0
    
    finally:
        maya.standalone.uninitialize()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('scene_file')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    
    sys.exit(main(args.scene_file, args.dry_run))
