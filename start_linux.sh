#!/bin/bash
clear
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
PYTHON=""
for cmd in python3 python; do
    if command -v "$cmd" &>/dev/null && [ "$($cmd -c 'import sys;print(sys.version_info.major)' 2>/dev/null)" = "3" ]; then
        PYTHON="$cmd"; break
    fi
done
[ -z "$PYTHON" ] && echo "Python 3 not found." && read && exit 1
"$PYTHON" -m pip install rich sendgrid --quiet --break-system-packages 2>/dev/null || \
"$PYTHON" -m pip install rich sendgrid --quiet 2>/dev/null
"$PYTHON" pseudomailer.py
read -p "Press Enter to close..."
