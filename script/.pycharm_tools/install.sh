#!/bin/bash
# PyCharm Maya Tools 자동 설치 스크립트
# 사용법: ./install.sh [project_path]

set -e  # 에러 발생 시 중단

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 헤더 출력
echo -e "${BLUE}"
echo "╔════════════════════════════════════════════════╗"
echo "║   PyCharm Maya Tools Installer                ║"
echo "║   MayaCharm Alternative Solution               ║"
echo "╚════════════════════════════════════════════════╝"
echo -e "${NC}"

# 프로젝트 경로 확인
if [ -z "$1" ]; then
    # 인자가 없으면 현재 디렉토리의 상위 확인
    if [ -f "../.pycharm_tools/install.sh" ]; then
        PROJECT_DIR=$(cd .. && pwd)
    elif [ -f ".pycharm_tools/install.sh" ]; then
        PROJECT_DIR=$(pwd)
    else
        echo -e "${RED}✗ Error: Project path not found${NC}"
        echo "Usage: $0 <project_path>"
        echo "Example: $0 /path/to/your/maya/project"
        exit 1
    fi
else
    PROJECT_DIR="$1"
fi

# 경로 정규화
PROJECT_DIR=$(cd "$PROJECT_DIR" && pwd)
TOOLS_DIR="$PROJECT_DIR/.pycharm_tools"

echo -e "${YELLOW}Installation Path:${NC} $PROJECT_DIR"
echo ""

# .pycharm_tools 디렉토리 생성
if [ ! -d "$TOOLS_DIR" ]; then
    mkdir -p "$TOOLS_DIR"
    echo -e "${GREEN}✓${NC} Created .pycharm_tools directory"
fi

# 필요한 파일들 복사 (이미 있으면 백업)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${YELLOW}Installing files...${NC}"

# 파일 복사 함수
copy_file() {
    local src="$1"
    local dest="$2"
    local filename=$(basename "$src")

    if [ -f "$dest" ]; then
        # 백업 생성
        cp "$dest" "$dest.backup.$(date +%Y%m%d_%H%M%S)"
        echo -e "${YELLOW}  ↻${NC} Backed up existing $filename"
    fi

    cp "$src" "$dest"
    echo -e "${GREEN}  ✓${NC} Installed $filename"
}

# 메인 스크립트 복사
copy_file "$SCRIPT_DIR/run_in_maya.py" "$TOOLS_DIR/run_in_maya.py"
copy_file "$SCRIPT_DIR/run_with_mayapy.sh" "$TOOLS_DIR/run_with_mayapy.sh"

# 문서 복사
copy_file "$SCRIPT_DIR/README.md" "$TOOLS_DIR/README.md"
copy_file "$SCRIPT_DIR/SETUP_GUIDE.md" "$TOOLS_DIR/SETUP_GUIDE.md"

# 실행 권한 부여
chmod +x "$TOOLS_DIR/run_in_maya.py"
chmod +x "$TOOLS_DIR/run_with_mayapy.sh"
chmod +x "$TOOLS_DIR/install.sh" 2>/dev/null || true

echo -e "${GREEN}✓${NC} Set executable permissions"
echo ""

# PyCharm 설정 정보 출력
echo -e "${BLUE}═══════════════════════════════════════════════${NC}"
echo -e "${YELLOW}Next Steps: Configure PyCharm External Tools${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════${NC}"
echo ""
echo "1. Open PyCharm Settings (Ctrl+Alt+S)"
echo "2. Go to: Tools > External Tools"
echo "3. Click ➕ (Add) button"
echo ""
echo -e "${YELLOW}Tool 1: Run with mayapy${NC}"
echo "  Name:              Run with mayapy"
echo "  Program:           \$ProjectFileDir\$/.pycharm_tools/run_with_mayapy.sh"
echo "  Arguments:         \$FilePath\$"
echo "  Working directory: \$FileDir\$"
echo ""
echo -e "${YELLOW}Tool 2: Run in Maya${NC}"
echo "  Name:              Run in Maya"
echo "  Program:           /usr/bin/python3"
echo "  Arguments:         \$ProjectFileDir\$/.pycharm_tools/run_in_maya.py \$FilePath\$"
echo "  Working directory: \$ProjectFileDir\$"
echo ""
echo -e "${BLUE}═══════════════════════════════════════════════${NC}"
echo -e "${GREEN}Installation Complete!${NC}"
echo ""
echo "📖 For detailed setup guide, see:"
echo "   $TOOLS_DIR/SETUP_GUIDE.md"
echo ""
echo "🧪 Test files available at:"
echo "   - test_mayapy_standalone.py (no Maya required)"
echo "   - test_maya_connection.py (requires running Maya)"
echo ""
