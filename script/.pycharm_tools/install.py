#!/usr/bin/env python3
"""
PyCharm Maya Tools 설치 스크립트
사용법: python3 install.py [project_path]
"""

import os
import sys
import shutil
from pathlib import Path
from datetime import datetime

# 색상
class Colors:
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    NC = '\033[0m'

def print_header():
    print(f"{Colors.BLUE}")
    print("╔════════════════════════════════════════════════╗")
    print("║   PyCharm Maya Tools Installer                ║")
    print("║   MayaCharm Alternative Solution               ║")
    print("╚════════════════════════════════════════════════╝")
    print(f"{Colors.NC}")

def main():
    print_header()

    # 프로젝트 경로 확인
    if len(sys.argv) > 1:
        project_dir = Path(sys.argv[1]).resolve()
    else:
        # 현재 디렉토리의 상위 확인
        script_dir = Path(__file__).parent
        if (script_dir / 'install.py').exists():
            project_dir = script_dir.parent
        else:
            print(f"{Colors.RED}✗ Error: Project path not found{Colors.NC}")
            print("Usage: python3 install.py <project_path>")
            print("Example: python3 install.py /path/to/your/maya/project")
            sys.exit(1)

    tools_dir = project_dir / '.pycharm_tools'

    print(f"{Colors.YELLOW}Installation Path:{Colors.NC} {project_dir}")
    print()

    # .pycharm_tools 디렉토리 생성
    if not tools_dir.exists():
        tools_dir.mkdir(parents=True)
        print(f"{Colors.GREEN}✓{Colors.NC} Created .pycharm_tools directory")
    else:
        print(f"{Colors.YELLOW}↻{Colors.NC} .pycharm_tools directory already exists")

    # 필요한 파일들 복사
    script_dir = Path(__file__).parent

    print(f"{Colors.YELLOW}Installing files...{Colors.NC}")

    files_to_copy = [
        'run_in_maya.py',
        'run_with_mayapy.sh',
        'README.md',
        'SETUP_GUIDE.md'
    ]

    for filename in files_to_copy:
        src = script_dir / filename
        dest = tools_dir / filename

        if not src.exists():
            print(f"{Colors.YELLOW}  ⚠{Colors.NC} {filename} not found, skipping")
            continue

        # 백업 생성
        if dest.exists():
            backup = dest.with_suffix(dest.suffix + f'.backup.{datetime.now().strftime("%Y%m%d_%H%M%S")}')
            shutil.copy2(dest, backup)
            print(f"{Colors.YELLOW}  ↻{Colors.NC} Backed up existing {filename}")

        shutil.copy2(src, dest)
        print(f"{Colors.GREEN}  ✓{Colors.NC} Installed {filename}")

    # 실행 권한 부여
    for script in ['run_in_maya.py', 'run_with_mayapy.sh', 'install.py']:
        script_path = tools_dir / script
        if script_path.exists():
            script_path.chmod(0o755)

    print(f"{Colors.GREEN}✓{Colors.NC} Set executable permissions")
    print()

    # PyCharm 설정 정보 출력
    print(f"{Colors.BLUE}{'═' * 47}{Colors.NC}")
    print(f"{Colors.YELLOW}Next Steps: Configure PyCharm External Tools{Colors.NC}")
    print(f"{Colors.BLUE}{'═' * 47}{Colors.NC}")
    print()
    print("1. Open PyCharm Settings (Ctrl+Alt+S)")
    print("2. Go to: Tools > External Tools")
    print("3. Click ➕ (Add) button")
    print()
    print(f"{Colors.YELLOW}Tool 1: Run with mayapy{Colors.NC}")
    print("  Name:              Run with mayapy")
    print("  Program:           $ProjectFileDir$/.pycharm_tools/run_with_mayapy.sh")
    print("  Arguments:         $FilePath$")
    print("  Working directory: $FileDir$")
    print()
    print(f"{Colors.YELLOW}Tool 2: Run in Maya{Colors.NC}")
    print("  Name:              Run in Maya")
    print("  Program:           /usr/bin/python3")
    print("  Arguments:         $ProjectFileDir$/.pycharm_tools/run_in_maya.py $FilePath$")
    print("  Working directory: $ProjectFileDir$")
    print()
    print(f"{Colors.BLUE}{'═' * 47}{Colors.NC}")
    print(f"{Colors.GREEN}Installation Complete!{Colors.NC}")
    print()
    print("📖 For detailed setup guide, see:")
    print(f"   {tools_dir / 'SETUP_GUIDE.md'}")
    print()
    print("🧪 Test files available:")
    print("   - test_mayapy_standalone.py (no Maya required)")
    print("   - test_maya_connection.py (requires running Maya)")
    print()

if __name__ == '__main__':
    main()
