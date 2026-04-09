# PyCharm Maya Tools 설정 가이드

MayaCharm 플러그인 대신 PyCharm의 External Tools 기능을 사용한 Maya 통합

## 설치된 도구

### 1. `run_in_maya.py`
- 실행 중인 Maya GUI로 코드 전송
- Maya Command Port 사용 (포트: 7001)
- 인터랙티브 개발에 유용

### 2. `run_with_mayapy.sh`
- mayapy로 스크립트 실행 (standalone)
- Maya GUI 없이 배치 실행
- 배치 처리 작업에 적합

## PyCharm 설정 방법

### 1. External Tools 등록

**Settings > Tools > External Tools**

#### Tool 1: Run in Maya (GUI)

- **Name:** `Run in Maya`
- **Program:** `/usr/bin/python3`
- **Arguments:** `$ProjectFileDir$/.pycharm_tools/run_in_maya.py $FilePath$`
- **Working directory:** `$ProjectFileDir$`
- **단축키:** `Ctrl+Alt+M` (선택)

#### Tool 2: Run with mayapy (Standalone)

- **Name:** `Run with mayapy`
- **Program:** `$ProjectFileDir$/.pycharm_tools/run_with_mayapy.sh`
- **Arguments:** `$FilePath$`
- **Working directory:** `$FileDir$`
- **단축키:** `Ctrl+Alt+P` (선택)

### 2. 사용 방법

#### Run in Maya (실행 중인 Maya로 전송)

1. **Maya 실행 후 Command Port 열기:**
   ```python
   # Maya Script Editor에서 실행
   import maya.cmds as cmds
   cmds.commandPort(name=":7001", sourceType="python")
   print("Command port opened on :7001")
   ```

2. **PyCharm에서 실행:**
   - 파일 열기
   - 우클릭 > `External Tools > Run in Maya`
   - 또는 단축키 `Ctrl+Alt+M`

3. **Maya에서 결과 확인**

#### Run with mayapy (Standalone 실행)

1. **PyCharm에서 실행:**
   - 파일 열기
   - 우클릭 > `External Tools > Run with mayapy`
   - 또는 단축키 `Ctrl+Alt+P`

2. **PyCharm 터미널에서 결과 확인**

### 3. Maya userSetup.py에 자동 실행 추가 (선택)

**파일:** `~/maya/2025/scripts/userSetup.py`

```python
import maya.cmds as cmds

# Maya 시작 시 자동으로 command port 열기
try:
    if not cmds.commandPort(':7001', query=True):
        cmds.commandPort(name=':7001', sourceType='python')
        print("✓ Maya command port opened on :7001")
except:
    pass
```

## 테스트 예제

### test_maya.py

```python
import maya.cmds as cmds
import maya.standalone

# Standalone 모드에서만 초기화 (GUI Maya에서는 불필요)
try:
    maya.standalone.initialize()
except:
    pass

# 간단한 테스트
print("Maya version:", cmds.about(version=True))
print("Available objects:", cmds.ls())

# Sphere 생성
sphere = cmds.polySphere(name='test_sphere', radius=2.0)
print(f"Created sphere: {sphere}")
```

## 단축키 요약

| 단축키 | 기능 | 용도 |
|--------|------|------|
| `Ctrl+Alt+M` | Run in Maya | 실행 중인 Maya로 코드 전송 |
| `Ctrl+Alt+P` | Run with mayapy | mayapy로 스크립트 실행 |

## 트러블슈팅

### "Connection refused" 에러
- Maya가 실행 중인지 확인
- Command port가 열렸는지 확인:
  ```python
  cmds.commandPort(':7001', query=True)  # True여야 함
  ```

### mayapy 실행 안됨
- mayapy 경로 확인:
  ```bash
  which /usr/autodesk/maya2025/bin/mayapy
  ```

### 권한 에러
```bash
chmod +x /storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter/script/.pycharm_tools/*.sh
```

## MayaCharm과 비교

| 기능 | MayaCharm | External Tools |
|------|-----------|----------------|
| Maya로 코드 전송 | ✓ | ✓ |
| mayapy 실행 | ✓ | ✓ |
| 디버거 연결 | ✓ | ✗ |
| 설정 간편함 | ✓ | ✓ |
| 최신 PyCharm 호환 | ✗ (2024.3 에러) | ✓ |
| 커스터마이징 | ✗ | ✓ |

## 장점

1. **플러그인 불필요** - PyCharm 기본 기능만 사용
2. **완전 커스터마이징** - Python 스크립트로 자유롭게 수정 가능
3. **버전 호환성** - PyCharm 버전 상관없이 작동
4. **디버깅 쉬움** - 스크립트를 직접 수정 가능
5. **프로젝트 포함** - `.pycharm_tools/` 디렉토리를 git으로 관리 가능
