# Maya & Rocky OS Scripts

Maya와 Rocky Linux 시스템 관리를 위한 스크립트 모음

## 📂 스크립트 위치

`/storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter/script/`

## 🔧 Maya 스크립트 (Command Port 사용)

실행 중인 Maya와 포트 7002로 통신하는 스크립트들

### 1. create_red_box.py
빨간색 박스 생성 (테스트용)
```bash
python script/create_red_box.py
```

### 2. list_textures.py
현재 씬의 모든 텍스처 파일 리스트
```bash
python script/list_textures.py
```

### 3. get_scene_info.py
씬 정보 수집 (버전, 파일명, 노드 개수 등)
```bash
python script/get_scene_info.py
```

### 4. red_box.mel
빨간색 박스 생성 (MEL 버전)
```mel
// Maya Script Editor에서 실행
source "script/red_box.mel";
```

## 🎯 Maya 배치 처리 스크립트 (mayapy 사용)

Standalone 모드로 Maya 씬 파일을 처리하는 스크립트들

### 5. texture_ch.py
텍스처 파일 경로를 Windows → Linux로 변환
```bash
# Dry run (미리보기)
mayapy script/texture_ch.py /path/to/scene.ma --dry-run

# 실제 변환 및 저장
mayapy script/texture_ch.py /path/to/scene.ma

# 새 파일로 저장
mayapy script/texture_ch.py scene.ma --save-as scene_linux.ma
```

### 6. reference_ch.py
레퍼런스 파일 경로 변환
```bash
mayapy script/reference_ch.py /path/to/scene.ma
mayapy script/reference_ch.py /path/to/scene.ma --dry-run
```

### 7. vray_ch.py
V-Ray 노드 경로 변환 (작성 예정)

### 8. xgen_ch.py
XGen 경로 변환 (작성 예정)

## 🐧 Rocky Linux 시스템 스크립트

### 9. check_maya_processes.sh
실행 중인 Maya 프로세스 및 Command Port 확인
```bash
./script/check_maya_processes.sh
```

출력 예시:
```
Found 11 Maya process(es):
  PID: 4169766  CPU:   0.3%  MEM:   1.3%  CMD: /usr/autodesk/maya2025/bin/maya.bin

Active ports:
  127.0.0.1:7002
  127.0.0.1:7001
```

### 10. scan_maya_scenes.sh
디렉토리 내 Maya 씬 파일 스캔
```bash
./script/scan_maya_scenes.sh /show/TPM2/scenes
```

## 📚 라이브러리

### maya_port_client.py
Maya Command Port 클라이언트 라이브러리

사용 예시:
```python
from maya_port_client import MayaCommandPort

maya = MayaCommandPort()
maya.connect()
result = maya.execute("import maya.cmds as cmds; cmds.about(version=True)")
print(result)
maya.close()
```

## 🚀 빠른 시작

### 1. Maya Command Port 열기
Maya Script Editor에서 실행:
```python
import maya.cmds as cmds
if not cmds.commandPort(':7002', query=True):
    cmds.commandPort(name=':7002', sourceType='python')
    print("✓ Command port opened on :7002")
```

### 2. 연결 테스트
```bash
python script/create_red_box.py
```

### 3. 씬 정보 확인
```bash
python script/get_scene_info.py
```

## 📝 경로 변환 규칙

Windows → Linux 경로 변환 예시:
```
C:/show/TPM2/textures/file.exr  →  /show/TPM2/textures/file.exr
C:\show\TPM2\textures\file.exr  →  /show/TPM2/textures/file.exr
//server/share/file.exr         →  /server/share/file.exr
```

## 🔍 트러블슈팅

### Command Port 연결 실패
```bash
# Maya 프로세스 확인
./script/check_maya_processes.sh

# 포트가 열려있는지 확인
netstat -tuln | grep 7002
```

### mayapy 명령 찾을 수 없음
```bash
# Maya 2024
/usr/autodesk/maya2024/bin/mayapy

# Maya 2025  
/usr/autodesk/maya2025/bin/mayapy

# Rez 환경
rez-env maya-2024 -- mayapy script.py
```

## 📌 주의사항

1. **백업**: 씬 파일 변환 전 반드시 백업
2. **Dry Run**: 실제 변환 전 `--dry-run` 옵션으로 미리보기
3. **경로 확인**: 변환된 경로가 실제로 존재하는지 확인
4. **권한**: 씬 파일 쓰기 권한 확인

## 🛠️ 개발 환경

- OS: Rocky Linux 9 (개발), Rocky Linux 8 (배포)
- Maya: 2024, 2025
- Python: 3.9+
- Rez: 패키지 관리

## 📖 추가 문서

- [CLAUDE.md](../CLAUDE.md) - 프로젝트 전체 문서
- [TEAM_WORKFLOW.md](../TEAM_WORKFLOW.md) - UI 개발 워크플로우
