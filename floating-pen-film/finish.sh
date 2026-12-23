set -e
../ai/bin/python mix.py | tail -1
ffmpeg -v error -y -i mix.wav -af "acompressor=threshold=-20dB:ratio=2:attack=20:release=200:makeup=2.0,volume=3.0dB,alimiter=limit=0.82:level=false" -ar 48000 mix_m.wav
until [ -f frames/G/G_0219.png ]; do pgrep -f "shots.py G final" >/dev/null || { [ -f frames/G/G_0219.png ] || { echo "RENDER STOPPED EARLY at $(ls frames/G | wc -l)"; exit 1; }; }; sleep 5; done
for k in A:7:105 B:0:75 C:5:90 D:0:90 E:0:105 F:0:75 G:0:220; do IFS=: read s a n <<<$k; for i in $(seq $a $((a+n-1))); do f=frames/$s/${s}_$(printf %04d $i).png; [ -s $f ] || { echo MISSING $f; exit 1; }; done; done; echo "all 760 frames present"
python3 post.py frames Accura_Floating_Pen_Film_1080p.mp4
ls -la Accura*; ffmpeg -hide_banner -i Accura_Floating_Pen_Film_1080p.mp4 -af ebur128=peak=true -f null - 2>&1 | tail -12 | grep -E "I:|Peak:"
