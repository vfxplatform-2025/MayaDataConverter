#!/bin/bash
# Check running Maya processes
# Usage: ./check_maya_processes.sh

echo "======================================================================"
echo "Maya Process Monitor"
echo "======================================================================"
echo "Hostname: $(hostname)"
echo "Date: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# Check Maya processes
MAYA_PROCS=$(ps aux | grep -i maya | grep -v grep | wc -l)

if [ $MAYA_PROCS -eq 0 ]; then
    echo "No Maya processes running."
else
    echo "Found $MAYA_PROCS Maya process(es):"
    echo "----------------------------------------------------------------------"
    ps aux | grep -i maya | grep -v grep | \
        awk '{printf "  PID: %-6s  CPU: %5s%%  MEM: %5s%%  CMD: %s\n", $2, $3, $4, substr($0, index($0,$11))}'
fi

echo ""

# Check command ports
echo "Checking Maya Command Ports..."
PORTS=$(netstat -tuln 2>/dev/null | grep -E ':(7001|7002|7003)' || echo "")

if [ -z "$PORTS" ]; then
    echo "  No Maya command ports detected (7001, 7002, 7003)"
else
    echo "  Active ports:"
    echo "$PORTS" | awk '{printf "    %s\n", $4}'
fi

echo "======================================================================"
