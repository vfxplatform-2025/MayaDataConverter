#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Maya Command Port Client
실행 중인 Maya와 소켓 통신으로 명령 전송
"""
import socket
import sys


class MayaCommandPort:
    """Maya Command Port 클라이언트"""

    def __init__(self, host='localhost', port=7002):
        self.host = host
        self.port = port
        self.socket = None

    def connect(self):
        """Maya Command Port 연결"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            print(f"✓ Connected to Maya on {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"✗ Connection failed: {e}")
            return False

    def execute(self, command, timeout=2.0):
        """
        Maya에 Python 명령 전송 및 결과 수신

        Args:
            command (str): Maya Python 명령
            timeout (float): 응답 대기 시간 (초)

        Returns:
            str: Maya에서 반환된 결과
        """
        if not self.socket:
            if not self.connect():
                return None

        try:
            # 소켓 타임아웃 설정
            self.socket.settimeout(timeout)

            # 명령 전송 (반드시 개행 문자 포함)
            full_command = command.encode('utf-8')
            if not full_command.endswith(b'\n'):
                full_command += b'\n'

            self.socket.sendall(full_command)

            # 결과 수신 (Maya는 결과를 즉시 반환하지 않을 수 있음)
            result = b''
            try:
                while True:
                    chunk = self.socket.recv(4096)
                    if not chunk:
                        break
                    result += chunk
                    # Maya는 결과 끝에 '\x00' 또는 '\n' 전송
                    if b'\x00' in chunk or chunk.endswith(b'\n'):
                        break
            except socket.timeout:
                # 타임아웃은 정상 (더 이상 데이터가 없음)
                pass

            # 결과 디코드
            if result:
                decoded = result.decode('utf-8').rstrip('\x00\n')
                return decoded if decoded else None
            return None

        except Exception as e:
            print(f"✗ Execute error: {e}")
            return None

    def close(self):
        """연결 종료"""
        if self.socket:
            self.socket.close()
            self.socket = None
            print("✓ Connection closed")


def test_connection():
    """Maya 연결 테스트"""
    print("=" * 60)
    print("Maya Command Port Connection Test")
    print("=" * 60)

    maya = MayaCommandPort()

    if not maya.connect():
        return 1

    # Maya 버전 확인
    print("\n[Test 1] Maya Version")
    result = maya.execute("import maya.cmds as cmds; cmds.about(version=True)")
    print(f"Result: {result}")

    # 씬 파일 경로 확인
    print("\n[Test 2] Current Scene File")
    result = maya.execute("import maya.cmds as cmds; cmds.file(q=True, sn=True)")
    print(f"Result: {result}")

    # 선택된 오브젝트 확인
    print("\n[Test 3] Selected Objects")
    result = maya.execute("import maya.cmds as cmds; cmds.ls(selection=True)")
    print(f"Result: {result}")

    # Transform 노드 개수
    print("\n[Test 4] Transform Nodes Count")
    result = maya.execute("import maya.cmds as cmds; len(cmds.ls(type='transform'))")
    print(f"Result: {result}")

    # File 노드 (텍스처) 개수
    print("\n[Test 5] File Texture Nodes Count")
    result = maya.execute("import maya.cmds as cmds; len(cmds.ls(type='file'))")
    print(f"Result: {result}")

    maya.close()

    print("=" * 60)
    print("Test Complete!")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(test_connection())
