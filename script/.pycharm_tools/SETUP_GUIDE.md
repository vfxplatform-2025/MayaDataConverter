# PyCharm External Tools 설정 가이드

## 📋 설정 순서

### 1단계: PyCharm Settings 열기

```
File > Settings (또는 Ctrl+Alt+S)
```

### 2단계: External Tools 메뉴로 이동

```
Tools > External Tools
```

### 3단계: Tool 추가 (➕ 버튼 클릭)

---

## 🔧 Tool 1: Run in Maya (실행 중인 Maya로 코드 전송)

**➕ Add 클릭 후 다음 정보 입력:**

| 항목 | 값 |
|------|-----|
| **Name** | `Run in Maya` |
| **Description** | `Send code to running Maya GUI` |
| **Program** | `/usr/bin/python3` |
| **Arguments** | `$ProjectFileDir$/.pycharm_tools/run_in_maya.py $FilePath$` |
| **Working directory** | `$ProjectFileDir$` |
| **Synchronize files after execution** | ✓ (체크) |
| **Open console for tool output** | ✓ (체크) |

**Advanced Options (펼치기):**
| 항목 | 값 |
|------|-----|
| **Make console active on message in stdout** | ✓ (체크) |
| **Make console active on message in stderr** | ✓ (체크) |

**OK 클릭**

---

## 🔧 Tool 2: Run with mayapy (Standalone 실행)

**➕ Add 클릭 후 다음 정보 입력:**

| 항목 | 값 |
|------|-----|
| **Name** | `Run with mayapy` |
| **Description** | `Execute script with mayapy (standalone)` |
| **Program** | `$ProjectFileDir$/.pycharm_tools/run_with_mayapy.sh` |
| **Arguments** | `$FilePath$` |
| **Working directory** | `$FileDir$` |
| **Synchronize files after execution** | ✓ (체크) |
| **Open console for tool output** | ✓ (체크) |

**Advanced Options (펼치기):**
| 항목 | 값 |
|------|-----|
| **Make console active on message in stdout** | ✓ (체크) |
| **Make console active on message in stderr** | ✓ (체크) |

**OK 클릭**

---

## ⌨️ 4단계: 단축키 설정 (선택 사항)

```
Settings > Keymap > External Tools
```

1. **Run in Maya** 찾기
   - 우클릭 > `Add Keyboard Shortcut`
   - `Ctrl+Alt+M` 입력
   - OK

2. **Run with mayapy** 찾기
   - 우클릭 > `Add Keyboard Shortcut`
   - `Ctrl+Alt+P` 입력
   - OK

---

## ✅ 5단계: 설정 확인

Settings 창에서 다음과 같이 보여야 합니다:

```
Tools
└── External Tools
    ├── Run in Maya
    │   Program: /usr/bin/python3
    │   Arguments: $ProjectFileDir$/.pycharm_tools/run_in_maya.py $FilePath$
    │
    └── Run with mayapy
        Program: $ProjectFileDir$/.pycharm_tools/run_with_mayapy.sh
        Arguments: $FilePath$
```

**Apply > OK 클릭**

---

## 🧪 테스트 방법

### Test 1: mayapy Standalone 테스트 (Maya 실행 불필요)

1. PyCharm에서 `test_mayapy_standalone.py` 파일 열기
2. 파일에서 **우클릭**
3. `External Tools > Run with mayapy` 선택
4. 또는 단축키 `Ctrl+Alt+P`

**예상 결과:**
```
==================================================
mayapy Standalone Test
==================================================
Initializing Maya standalone...
✓ Maya standalone initialized
Maya Version: 2025
✓ New scene created
✓ Created cube: test_cube
✓ Created sphere: test_sphere
✓ Moved sphere to (3, 0, 0)

Transform nodes in scene:
  - front
  - persp
  - side
  - top
  - test_cube
  - test_sphere

Total objects: 20
✓ Scene saved to: /tmp/pycharm_maya_test.ma
==================================================
Test Complete!
==================================================
```

---

### Test 2: Run in Maya 테스트 (Maya 실행 필요)

**준비 단계:**

1. **Maya 2025 실행**
   ```bash
   m24  # 또는 Maya GUI 직접 실행
   ```

2. **Maya Script Editor에서 Command Port 열기:**
   - Windows > General Editors > Script Editor
   - Python 탭에서 다음 코드 실행:
   ```python
   import maya.cmds as cmds
   cmds.commandPort(name=":7001", sourceType="python")
   print("✓ Command port opened on :7001")
   ```

**테스트 실행:**

1. PyCharm에서 `test_maya_connection.py` 파일 열기
2. 파일에서 **우클릭**
3. `External Tools > Run in Maya` 선택
4. 또는 단축키 `Ctrl+Alt+M`

**예상 결과 (PyCharm 콘솔):**
```
Sending test_maya_connection.py to Maya...
✓ Code sent to Maya on port 7001
```

**예상 결과 (Maya Script Editor):**
```
==================================================
Maya Connection Test
==================================================
Maya Version: 2025
Current Scene: Untitled
Total Objects in Scene: 8
✓ Created sphere: pycharm_test_sphere
✓ Moved sphere to (0, 5, 0)
✓ Applied red shader
==================================================
Test Complete!
==================================================
```

**Maya Viewport:** 빨간색 구체가 (0, 5, 0) 위치에 생성됨

---

## 🎯 사용 방법 요약

### 방법 1: 우클릭 메뉴

파일 또는 에디터에서 우클릭:
```
External Tools
├── Run in Maya          (Maya GUI로 전송)
└── Run with mayapy      (Standalone 실행)
```

### 방법 2: 단축키

| 단축키 | 기능 |
|--------|------|
| `Ctrl+Alt+M` | Run in Maya |
| `Ctrl+Alt+P` | Run with mayapy |

### 방법 3: Tools 메뉴

```
Tools > External Tools > Run in Maya (또는 Run with mayapy)
```

---

## 🔍 트러블슈팅

### ❌ "Connection refused" 에러

**원인:** Maya가 실행되지 않았거나 command port가 열리지 않음

**해결:**
```python
# Maya Script Editor에서 실행
import maya.cmds as cmds
cmds.commandPort(name=":7001", sourceType="python")
```

**확인:**
```python
# Maya에서 포트가 열렸는지 확인
cmds.commandPort(':7001', query=True)  # True가 나와야 함
```

---

### ❌ "Permission denied" 에러

**원인:** 스크립트 실행 권한 없음

**해결:**
```bash
chmod +x /storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter/script/.pycharm_tools/*.sh
chmod +x /storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter/script/.pycharm_tools/*.py
```

---

### ❌ mayapy 실행 안됨

**원인:** mayapy 경로 문제

**확인:**
```bash
ls -la /usr/autodesk/maya2025/bin/mayapy
```

**수정:** `.pycharm_tools/run_with_mayapy.sh` 파일에서 MAYAPY 경로 수정

---

### ❌ $ProjectFileDir$ 변수 인식 안됨

**원인:** PyCharm 프로젝트가 제대로 열리지 않음

**해결:**
1. `File > Open`
2. `/storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter` 폴더 선택
3. "Open as Project" 선택

---

## 📝 Maya userSetup.py 자동 실행 설정 (선택)

Maya 시작 시 자동으로 command port를 여는 방법:

**파일 생성:** `~/maya/2025/scripts/userSetup.py`

```python
import maya.cmds as cmds

def setup_command_port():
    """Maya 시작 시 command port 자동 열기"""
    port = 7001
    try:
        # 이미 열려있는지 확인
        if cmds.commandPort(f':{port}', query=True):
            print(f"✓ Command port :{port} is already open")
        else:
            # 포트 열기
            cmds.commandPort(name=f':{port}', sourceType='python')
            print(f"✓ Command port opened on :{port}")
    except Exception as e:
        print(f"✗ Failed to open command port: {e}")

# Maya 시작 시 자동 실행
setup_command_port()
```

이제 Maya를 실행할 때마다 자동으로 포트가 열립니다!

---

## 🎉 완료!

이제 PyCharm에서 Maya 코드를 실행할 수 있습니다.

**다음 단계:**
1. `test_mayapy_standalone.py` 테스트 (Maya 실행 불필요)
2. Maya 실행 후 command port 열기
3. `test_maya_connection.py` 테스트
4. 실제 프로젝트 개발 시작!
