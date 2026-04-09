#!/bin/bash
# Scan Maya scene files in directory
# Usage: ./scan_maya_scenes.sh /show/TPM2/scenes

SCENES_DIR="${1:-/show/TPM2/scenes}"

echo "======================================================================"
echo "Maya Scene Scanner"
echo "======================================================================"
echo "Directory: $SCENES_DIR"
echo ""

if [ ! -d "$SCENES_DIR" ]; then
    echo "Error: Directory not found: $SCENES_DIR"
    exit 1
fi

echo "Scanning for Maya files..."
echo ""

# Count files
MA_COUNT=$(find "$SCENES_DIR" -name "*.ma" 2>/dev/null | wc -l)
MB_COUNT=$(find "$SCENES_DIR" -name "*.mb" 2>/dev/null | wc -l)
TOTAL=$((MA_COUNT + MB_COUNT))

echo "Found:"
echo "  Maya ASCII (.ma):  $MA_COUNT files"
echo "  Maya Binary (.mb): $MB_COUNT files"
echo "  Total:             $TOTAL files"
echo ""

if [ $TOTAL -eq 0 ]; then
    echo "No Maya scene files found."
    exit 0
fi

echo "Recent files (last 10):"
echo "----------------------------------------------------------------------"
find "$SCENES_DIR" -name "*.ma" -o -name "*.mb" 2>/dev/null | \
    xargs ls -lht 2>/dev/null | head -10 | \
    awk '{printf "  %s %s  %-8s  %s\n", $6, $7, $5, $9}'

echo "======================================================================"
