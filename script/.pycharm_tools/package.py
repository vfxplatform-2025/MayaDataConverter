#!/usr/bin/env python3
"""
PyCharm Maya Tools 배포 패키지 생성 스크립트
사용법: python3 package.py
"""

import os
import shutil
import tarfile
from datetime import datetime
from pathlib import Path

# 색상 정의
class Colors:
    BLUE = '\033[0;34m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    NC = '\033[0m'

def print_header():
    print(f"{Colors.BLUE}")
    print("╔════════════════════════════════════════════════╗")
    print("║   PyCharm Maya Tools Packager                 ║")
    print("╚════════════════════════════════════════════════╝")
    print(f"{Colors.NC}")

def main():
    print_header()

    # 경로 설정
    script_dir = Path(__file__).parent
    parent_dir = script_dir.parent

    # 버전 정보
    version = datetime.now().strftime("%Y.%m.%d")
    package_name = f"pycharm-maya-tools-{version}"
    package_dir = Path(f"/tmp/{package_name}")
    archive_name = f"{package_name}.tar.gz"

    print(f"{Colors.YELLOW}Version:{Colors.NC} {version}")
    print(f"{Colors.YELLOW}Package:{Colors.NC} {archive_name}")
    print()

    # 임시 디렉토리 생성
    if package_dir.exists():
        shutil.rmtree(package_dir)
    package_dir.mkdir(parents=True)

    print(f"{Colors.YELLOW}Copying files...{Colors.NC}")

    # 필수 파일 복사
    files_to_copy = [
        'run_in_maya.py',
        'run_with_mayapy.sh',
        'install.sh',
        'README.md',
        'SETUP_GUIDE.md'
    ]

    for filename in files_to_copy:
        src = script_dir / filename
        if src.exists():
            shutil.copy2(src, package_dir / filename)
            print(f"{Colors.GREEN}  ✓{Colors.NC} {filename}")

    # 테스트 파일 복사
    test_files = [
        'test_mayapy_standalone.py',
        'test_maya_connection.py'
    ]

    for filename in test_files:
        src = parent_dir / filename
        if src.exists():
            shutil.copy2(src, package_dir / filename)
            print(f"{Colors.GREEN}  ✓{Colors.NC} {filename}")

    # LICENSE 생성
    license_content = """MIT License

Copyright (c) 2025 M83 VFX Studio

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

    (package_dir / 'LICENSE').write_text(license_content)
    print(f"{Colors.GREEN}  ✓{Colors.NC} LICENSE")

    # INSTALL.md 생성
    install_content = """# PyCharm Maya Tools - Quick Installation

## One-Line Install

```bash
curl -L https://github.com/YOUR_REPO/pycharm-maya-tools/releases/latest/download/install.sh | bash -s -- /path/to/your/project
```

## Manual Installation

1. **Download and Extract**
   ```bash
   tar -xzf pycharm-maya-tools-*.tar.gz
   cd pycharm-maya-tools-*
   ```

2. **Run Installer**
   ```bash
   chmod +x install.sh
   ./install.sh /path/to/your/maya/project
   ```

3. **Configure PyCharm**
   - Open PyCharm Settings (`Ctrl+Alt+S`)
   - Go to `Tools > External Tools`
   - Add two tools (see SETUP_GUIDE.md)

## What's Included

- `run_in_maya.py` - Send code to running Maya
- `run_with_mayapy.sh` - Execute with mayapy standalone
- `install.sh` - Automatic installer
- `SETUP_GUIDE.md` - Detailed configuration guide
- `test_*.py` - Test scripts

## Requirements

- PyCharm (any version)
- Maya 2018+ with mayapy
- Python 3.x
- Linux/macOS (Windows compatible)

## Support

For issues and questions, see README.md or contact TD team.
"""

    (package_dir / 'INSTALL.md').write_text(install_content)
    print(f"{Colors.GREEN}  ✓{Colors.NC} INSTALL.md")

    # 실행 권한 설정
    for script in ['install.sh', 'run_with_mayapy.sh', 'run_in_maya.py']:
        script_path = package_dir / script
        if script_path.exists():
            script_path.chmod(0o755)

    # tar.gz 생성
    archive_path = Path('/tmp') / archive_name
    with tarfile.open(archive_path, 'w:gz') as tar:
        tar.add(package_dir, arcname=package_name)

    # 원본 프로젝트로 복사
    dest_path = parent_dir / archive_name
    shutil.copy2(archive_path, dest_path)

    # 파일 크기
    file_size = dest_path.stat().st_size
    if file_size < 1024:
        size_str = f"{file_size} B"
    elif file_size < 1024 * 1024:
        size_str = f"{file_size / 1024:.1f} KB"
    else:
        size_str = f"{file_size / (1024 * 1024):.1f} MB"

    print()
    print(f"{Colors.BLUE}═══════════════════════════════════════════════{Colors.NC}")
    print(f"{Colors.GREEN}✓ Package created successfully!{Colors.NC}")
    print(f"{Colors.BLUE}═══════════════════════════════════════════════{Colors.NC}")
    print()
    print(f"{Colors.YELLOW}Package Info:{Colors.NC}")
    print(f"  Name:     {archive_name}")
    print(f"  Size:     {size_str}")
    print(f"  Location: {dest_path}")
    print()
    print(f"{Colors.YELLOW}Distribution:{Colors.NC}")
    print("  1. Upload to GitHub Releases")
    print("  2. Share via internal file server")
    print(f"  3. Install with: tar -xzf {archive_name} && cd {package_name} && ./install.sh /path/to/project")
    print()
    print(f"{Colors.YELLOW}Files included:{Colors.NC}")

    with tarfile.open(archive_path, 'r:gz') as tar:
        for member in tar.getmembers():
            print(f"  - {member.name}")

    # 정리
    shutil.rmtree(package_dir)

    print()
    print(f"{Colors.GREEN}Done!{Colors.NC}")

if __name__ == '__main__':
    main()
