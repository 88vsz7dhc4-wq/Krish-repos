# one worker: Cycles already uses every core, two workers halve throughput
r(){ timeout 7000 python3 shots.py $1 final $2 $3 $4 2>&1 | grep -E "Error|line " | grep -v CUEW; echo "$(date +%T) $1 $2 done"; }
r C 5:95 75 4; r D 0:90 75 4; r B 0:75 75 4; r A 7:112 75 4; r E 0:105 85 5; r F 0:75 100 4; r G 0:220 100 4
