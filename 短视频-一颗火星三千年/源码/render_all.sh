#!/bin/bash
# 分段并行渲染整条画面（每一帧只跟时间有关，拆成多少段都一样），渲过的段不重渲
# ./render_all.sh <输出目录> <缩放> <同时几个> [每段秒数] [起] [止]
cd "$(dirname "$0")"; export NODE_PATH=${NODE_PATH:-$(npm root -g)}
D=$1; SC=${2:-1}; J=${3:-3}; SEG=${4:-2.5}; A=${5:-0}; B=${6:-45.5}; mkdir -p "$D"
python3 - "$SEG" "$A" "$B" <<'P' > "$D/list.txt"
import sys
s, a, b = map(float, sys.argv[1:4]); f = round(a * 30); F = round(b * 30); n = round(s * 30); i = 0
while f < F: g = min(f + n, F); print(f"{i:03d} {f / 30:.6f} {g / 30:.6f}"); f = g; i += 1
P
export D SC
xargs -P "$J" -L 1 bash -c 'o="$D/s$0.mp4"; [ -f "$D/s$0.ok" ] && exit 0; node render.js --out "$o" --from $1 --to $2 --scale $SC --crf ${CRF:-10} --preset veryfast > "$D/s$0.log" 2>&1 && touch "$D/s$0.ok" && echo "$0 完 $(date +%T)"' < "$D/list.txt"
ls "$D"/s*.mp4 | sort | sed "s/.*\///; s/.*/file '&'/" > "$D/concat.txt"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$D/concat.txt" -c copy "$D/all.mp4" && ffprobe -v error -show_entries format=duration:stream=nb_frames,width,height -of csv=p=0 "$D/all.mp4"
