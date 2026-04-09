# PyCharm 빠른 설정 가이드

## ✅ 설치 완료!

파일이 이미 설치되어 있습니다:
- ✓ run_in_maya.py
- ✓ run_with_mayapy.sh
- ✓ SETUP_GUIDE.md
- ✓ README.md

## 🚀 PyCharm 설정 (5분)

### 1단계: Settings 열기

**PyCharm에서:**
- `File > Settings` (또는 `Ctrl+Alt+S`)

### 2단계: External Tools로 이동

**왼쪽 메뉴:**
- `Tools > External Tools` 클릭

### 3단계: 첫 번째 도구 추가

**➕ (Add) 버튼 클릭 후:**

```
Name: Run with mayapy
Description: Execute script with mayapy (standalone)

Program: $ProjectFileDir$/.pycharm_tools/run_with_mayapy.sh
Arguments: $FilePath$
Working directory: $FileDir$

✅ Synchronize files after execution
✅ Open console for tool output
```

**OK 클릭**

### 4단계: 두 번째 도구 추가

**➕ (Add) 버튼 다시 클릭:**

```
Name: Run in Maya
Description: Send code to running Maya GUI

Program: /usr/bin/python3
Arguments: $ProjectFileDir$/.pycharm_tools/run_in_maya.py $FilePath$
Working directory: $ProjectFileDir$

✅ Synchronize files after execution
✅ Open console for tool output
```

**OK 클릭**

### 5단계: 단축키 설정 (선택)

**Settings > Keymap:**
- 검색창에 "External Tools" 입력
- `Run with mayapy` 우클릭 > Add Keyboard Shortcut > `Ctrl+Alt+P`
- `Run in Maya` 우클릭 > Add Keyboard Shortcut > `Ctrl+Alt+M`

**Apply > OK**

---

## 🧪 테스트

### Test 1: mayapy (Maya 실행 불필요)

1. PyCharm에서 `test_mayapy_standalone.py` 열기
2. 파일에서 **우클릭**
3. `External Tools > Run with mayapy` 선택
4. 또는 `Ctrl+Alt+P`

**예상 결과:**
```
mayapy Standalone Test
✓ Maya standalone initialized
Maya Version: 2025
✓ Created cube: test_cube
✓ Created sphere: test_sphere
Test Complete!
```

### Test 2: Run in Maya (Maya 실행 필요)

**준비:**
1. Maya 2025 실행 (`m24` 또는 GUI로)
2. Maya Script Editor에서:
   ```python
   import maya.cmds as cmds
   cmds.commandPort(name=":7001", sourceType="python")
   print("✓ Command port opened")
   ```

**테스트:**
1. PyCharm에서 `test_maya_connection.py` 열기
2. **우클릭 > External Tools > Run in Maya**
3. 또는 `Ctrl+Alt+M`

**예상 결과:**
- PyCharm: "✓ Code sent to Maya"
- Maya Viewport: 빨간 구체 생성됨

---

## 📝 사용법 요약

### 파일 실행하기

| 방법 | 단축키 | 용도 |
|------|--------|------|
| 우클릭 > External Tools > Run with mayapy | `Ctrl+Alt+P` | mayapy standalone |
| 우클릭 > External Tools > Run in Maya | `Ctrl+Alt+M` | 실행중인 Maya로 전송 |

### Maya Command Port 자동 열기 (선택)

`~/maya/2025/scripts/userSetup.py` 생성:
```python
import maya.cmds as cmds
try:
    if not cmds.commandPort(':7001', query=True):
        cmds.commandPort(name=':7001', sourceType='python')
        print("✓ Command port opened on :7001")
except:
    pass
```

이제 Maya를 실행할 때마다 자동으로 포트가 열립니다!

---

## ✅ 설정 완료 체크리스트

- [ ] External Tools에 "Run with mayapy" 추가됨
- [ ] External Tools에 "Run in Maya" 추가됨
- [ ] 단축키 설정 완료 (선택)
- [ ] test_mayapy_standalone.py 테스트 성공
- [ ] Maya command port 열림
- [ ] test_maya_connection.py 테스트 성공

---

## 🎉 완료!

이제 PyCharm에서 Maya 개발을 시작할 수 있습니다!

궁금한 점은 SETUP_GUIDE.md를 참조하세요.
