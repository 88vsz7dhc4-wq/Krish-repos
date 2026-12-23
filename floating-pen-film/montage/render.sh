#!/bin/bash
cd "$(dirname "$0")"
for k in a b 6 8 1 5 2 3 4 70 71 72 73 74 75 76 77 9; do for try in 1 2 3; do python3 shots2.py $k final : 100 4 2>&1 | grep --line-buffered -E "FRAME|Error" ; [ ${PIPESTATUS[0]} = 0 ] && break; done; echo "SHOT $k done $(date +%T)"; done
echo ALLDONE
