#!/bin/bash
cd "$(dirname "$0")"; unset IN OD CS SRC EXT SC
while ! grep -q ALLDONE render.log; do sleep 3; done
for k in 'a 39:40' 'b 0:60' '8 0:48'; do set -- $k; python3 shots2.py $1 final $2 100 4 2>&1 | grep --line-buffered -E "FRAME|Error"; done
python3 - <<'P' || exit 1
import os,sys
from comp import path
m=[path(i) for i in range(480) if not os.path.exists(path(i))];print('missing',m[:5],len(m));sys.exit(bool(m))
P
echo COMP $(date +%T); P=4 python3 comp.py 0:480 || exit 1
echo UPSCALE $(date +%T); ../ai/bin/python up2.py 0:480 || exit 1
echo CHAINDONE $(date +%T)
