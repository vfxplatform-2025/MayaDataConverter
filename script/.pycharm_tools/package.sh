#!/bin/bash
# PyCharm Maya Tools 배포 패키지 생성 스크립트
# 사용법: ./package.sh

set -e

# 색상 정의
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# 헤더
echo -e "${BLUE}"
echo "╔════════════════════════════════════════════════╗"
echo "║   PyCharm Maya Tools Packager                 ║"
echo "╚════════════════════════════════════════════════╝"
echo -e "${NC}"

# 현재 디렉토리
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PARENT_DIR="$(dirname "$SCRIPT_DIR")"

# 버전 정보
VERSION=$(date +%Y.%m.%d)
PACKAGE_NAME="pycharm-maya-tools-${VERSION}"
PACKAGE_DIR="/tmp/${PACKAGE_NAME}"
ARCHIVE_NAME="${PACKAGE_NAME}.tar.gz"

echo -e "${YELLOW}Version:${NC} $VERSION"
echo -e "${YELLOW}Package:${NC} $ARCHIVE_NAME"
echo ""

# 임시 디렉토리 생성
rm -rf "$PACKAGE_DIR"
mkdir -p "$PACKAGE_DIR"

echo -e "${YELLOW}Copying files...${NC}"

# 필수 파일 복사
cp "$SCRIPT_DIR/run_in_maya.py" "$PACKAGE_DIR/"
cp "$SCRIPT_DIR/run_with_mayapy.sh" "$PACKAGE_DIR/"
cp "$SCRIPT_DIR/install.sh" "$PACKAGE_DIR/"
cp "$SCRIPT_DIR/README.md" "$PACKAGE_DIR/"
cp "$SCRIPT_DIR/SETUP_GUIDE.md" "$PACKAGE_DIR/"

# 테스트 파일 복사 (있으면)
if [ -f "$PARENT_DIR/test_mayapy_standalone.py" ]; then
    cp "$PARENT_DIR/test_mayapy_standalone.py" "$PACKAGE_DIR/"
    echo -e "${GREEN}  ✓${NC} test_mayapy_standalone.py"
fi

if [ -f "$PARENT_DIR/test_maya_connection.py" ]; then
    cp "$PARENT_DIR/test_maya_connection.py" "$PACKAGE_DIR/"
    echo -e "${GREEN}  ✓${NC} test_maya_connection.py"
fi

# 라이센스 생성
cat > "$PACKAGE_DIR/LICENSE" << 'EOF'
MIT License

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
EOF

echo -e "${GREEN}  ✓${NC} LICENSE"

# INSTALL.md 생성
cat > "$PACKAGE_DIR/INSTALL.md" << 'EOF'
# PyCharm Maya Tools - Quick Installation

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
- Linux/macOS (Windows support coming soon)

## Support

For issues and questions, see README.md or contact TD team.
EOF

echo -e "${GREEN}  ✓${NC} INSTALL.md"

# 실행 권한 설정
chmod +x "$PACKAGE_DIR/install.sh"
chmod +x "$PACKAGE_DIR/run_with_mayapy.sh"
chmod +x "$PACKAGE_DIR/run_in_maya.py"

# 패키지 생성
cd /tmp
tar -czf "$ARCHIVE_NAME" "$PACKAGE_NAME"

# 원본 프로젝트로 복사
cp "/tmp/$ARCHIVE_NAME" "$PARENT_DIR/"

# 파일 정보
FILE_SIZE=$(du -h "$PARENT_DIR/$ARCHIVE_NAME" | cut -f1)

echo ""
echo -e "${BLUE}═══════════════════════════════════════════════${NC}"
echo -e "${GREEN}✓ Package created successfully!${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════${NC}"
echo ""
echo -e "${YELLOW}Package Info:${NC}"
echo "  Name:     $ARCHIVE_NAME"
echo "  Size:     $FILE_SIZE"
echo "  Location: $PARENT_DIR/$ARCHIVE_NAME"
echo ""
echo -e "${YELLOW}Distribution:${NC}"
echo "  1. Upload to GitHub Releases"
echo "  2. Share via internal file server"
echo "  3. Install with: tar -xzf $ARCHIVE_NAME && cd $PACKAGE_NAME && ./install.sh /path/to/project"
echo ""
echo -e "${YELLOW}Files included:${NC}"
tar -tzf "$PARENT_DIR/$ARCHIVE_NAME" | sed 's/^/  - /'
echo ""

# 정리
rm -rf "$PACKAGE_DIR"

echo -e "${GREEN}Done!${NC}"
