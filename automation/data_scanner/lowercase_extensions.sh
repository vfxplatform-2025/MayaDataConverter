#!/bin/bash
################################################################################
# 파일 확장자 소문자 변환 스크립트
#
# 사용법:
#   ./lowercase_extensions.sh [디렉토리] [옵션]
#   ./lowercase_extensions.sh -r                    # 현재 폴더 하위 전체 실제 변경
#
# 옵션:
#   -h, --help          도움말 출력
#   -r, --rename        실제로 파일명 변경 (디렉토리 미지정시 현재 폴더)
#   -e, --ext <확장자>  특정 확장자만 처리 (예: jpg,png,tif)
#
# 예시:
#   ./lowercase_extensions.sh /show/TPM2/X          # 출력만 (dry-run)
#   ./lowercase_extensions.sh /show/TPM2/X -r       # 실제 변경
#   ./lowercase_extensions.sh . -e jpg,png          # jpg, png만 대상
#   ./lowercase_extensions.sh -r                    # 현재 폴더 하위 전체 실제 변경
################################################################################

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 기본값
TARGET_DIR=""
DO_RENAME=false
SPECIFIC_EXTS=""

################################################################################
# 도움말 출력
################################################################################
show_help() {
    cat << EOF
파일 확장자 소문자 변환 스크립트

사용법:
    $0 [디렉토리] [옵션]
    $0 -r                              # 현재 폴더 하위 전체 실제 변경

옵션:
    -h, --help          도움말 출력
    -r, --rename        실제로 파일명 변경 (디렉토리 미지정시 현재 폴더)
    -e, --ext <확장자>  특정 확장자만 처리 (쉼표로 구분)

예시:
    $0 /show/TPM2/X                    # /show/TPM2/X 하위 모든 파일 검색 (출력만)
    $0 /show/TPM2/X -r                 # 실제 파일명 변경
    $0 . -e jpg,png,tif                # 현재 디렉토리에서 jpg,png,tif만 검색
    $0 /textures -e JPG -r             # JPG 파일만 jpg로 변경
    $0 -r                              # 현재 폴더 하위 전체 실제 변경

EOF
}

################################################################################
# 인자 파싱
################################################################################
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        -r|--rename)
            DO_RENAME=true
            shift
            ;;
        -e|--ext)
            SPECIFIC_EXTS="$2"
            shift 2
            ;;
        *)
            TARGET_DIR="$1"
            shift
            ;;
    esac
done

################################################################################
# 디렉토리 미지정시 현재 폴더 사용
################################################################################
if [ -z "$TARGET_DIR" ]; then
    if [ "$DO_RENAME" = true ]; then
        TARGET_DIR="."
        echo -e "${YELLOW}⚡ 디렉토리 미지정 - 현재 폴더 사용: $(pwd)${NC}"
    else
        echo -e "${RED}✗ 디렉토리를 지정하거나 -r 옵션을 사용하세요${NC}"
        echo -e "   예: $0 /path/to/dir      # 출력만 (dry-run)"
        echo -e "   예: $0 /path/to/dir -r   # 실제 변경"
        echo -e "   예: $0 -r                # 현재 폴더 하위 전체 실제 변경"
        exit 1
    fi
fi

################################################################################
# 유효성 체크
################################################################################
if [ ! -d "$TARGET_DIR" ]; then
    echo -e "${RED}✗ 디렉토리가 존재하지 않습니다: $TARGET_DIR${NC}"
    exit 1
fi

################################################################################
# 시작 메시지
################################################################################
echo "================================================================================"
echo -e "${BLUE}🔍 파일 확장자 소문자 변환 도구${NC}"
echo "================================================================================"
echo "대상 디렉토리: $TARGET_DIR"
echo "모드: $([ "$DO_RENAME" = true ] && echo -e "${RED}실제 변경 (RENAME)${NC}" || echo -e "${GREEN}출력만 (DRY-RUN)${NC}")"
[ -n "$SPECIFIC_EXTS" ] && echo "대상 확장자: $SPECIFIC_EXTS"
echo "================================================================================"
echo ""

################################################################################
# 파일 검색 및 처리
################################################################################
count=0
renamed_count=0

# 특정 확장자 지정된 경우 패턴 생성
if [ -n "$SPECIFIC_EXTS" ]; then
    # 쉼표로 구분된 확장자를 배열로 변환
    IFS=',' read -ra EXT_ARRAY <<< "$SPECIFIC_EXTS"

    # 각 확장자의 대문자 버전 검색
    for ext in "${EXT_ARRAY[@]}"; do
        # 확장자 앞뒤 공백 제거
        ext=$(echo "$ext" | xargs)
        upper_ext=$(echo "$ext" | tr '[:lower:]' '[:upper:]')

        # 대문자 확장자 파일 검색
        while IFS= read -r -d '' filepath; do
            ((count++))

            # 파일명과 경로 분리
            dir=$(dirname "$filepath")
            filename=$(basename "$filepath")

            # 확장자 분리
            name="${filename%.*}"
            current_ext="${filename##*.}"

            # 확장자가 파일명 전체인 경우 (예: .gitignore)
            if [ "$name" = "" ]; then
                continue
            fi

            # 소문자 확장자 생성
            lower_ext=$(echo "$current_ext" | tr '[:upper:]' '[:lower:]')

            # 대문자가 포함되어 있는지 확인
            if [ "$current_ext" != "$lower_ext" ]; then
                new_filename="${name}.${lower_ext}"
                new_filepath="${dir}/${new_filename}"

                echo -e "${YELLOW}[$count]${NC} $filepath"
                echo -e "    → ${GREEN}$new_filepath${NC}"

                if [ "$DO_RENAME" = true ]; then
                    if mv "$filepath" "$new_filepath" 2>/dev/null; then
                        echo -e "    ${GREEN}✓ 변경 완료${NC}"
                        ((renamed_count++))
                    else
                        echo -e "    ${RED}✗ 변경 실패${NC}"
                    fi
                fi
                echo ""
            fi
        done < <(find "$TARGET_DIR" -type f -name "*.${upper_ext}" -print0)
    done
else
    # 모든 파일 검색
    while IFS= read -r -d '' filepath; do
        # 파일명과 경로 분리
        dir=$(dirname "$filepath")
        filename=$(basename "$filepath")

        # 확장자 분리
        if [[ "$filename" == *.* ]]; then
            name="${filename%.*}"
            current_ext="${filename##*.}"

            # 확장자가 파일명 전체인 경우 (예: .gitignore)
            if [ "$name" = "" ]; then
                continue
            fi

            # 소문자 확장자 생성
            lower_ext=$(echo "$current_ext" | tr '[:upper:]' '[:lower:]')

            # 대문자가 포함되어 있는지 확인
            if [ "$current_ext" != "$lower_ext" ]; then
                ((count++))

                new_filename="${name}.${lower_ext}"
                new_filepath="${dir}/${new_filename}"

                echo -e "${YELLOW}[$count]${NC} $filepath"
                echo -e "    → ${GREEN}$new_filepath${NC}"

                if [ "$DO_RENAME" = true ]; then
                    if mv "$filepath" "$new_filepath" 2>/dev/null; then
                        echo -e "    ${GREEN}✓ 변경 완료${NC}"
                        ((renamed_count++))
                    else
                        echo -e "    ${RED}✗ 변경 실패${NC}"
                    fi
                fi
                echo ""
            fi
        fi
    done < <(find "$TARGET_DIR" -type f -print0)
fi

################################################################################
# 결과 출력
################################################################################
echo "================================================================================"
if [ "$DO_RENAME" = true ]; then
    echo -e "${GREEN}✓ 총 ${count}개 파일 발견, ${renamed_count}개 변경 완료${NC}"
else
    echo -e "${BLUE}총 ${count}개 파일 발견 (DRY-RUN - 실제 변경하려면 -r 옵션 사용)${NC}"
fi
echo "================================================================================"
