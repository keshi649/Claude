#!/bin/bash
# 出几张静帧拼成一张看：./sheet.sh 名字 "镜头" "时刻,时刻" [贴图] [列]
cd "$(dirname "$0")"; D=out/$1; mkdir -p "$D"; find "$D" -name '*.png' -delete; Q="only=$2"; [ -n "$4" ] && Q="$Q&tex=$4"
NODE_PATH=$(npm root -g) node render.js --query "$Q" --stills "$3" --dir "$D" --scale ${SC:-0.5} 2>&1 | grep -v "Failed to load\|缺图\|^$" | grep -iE "error|[0-9]{2}s$|warn" | (grep -iE "error|warn" -A 6 || true; cat) | tail -${L:-3}
ffmpeg -y -loglevel error -pattern_type glob -i "$D/t*.png" -filter_complex "scale=${WD:-900}:-2,tile=${5:-2}x$(( ($(ls $D/t*.png | wc -l) + ${5:-2} - 1) / ${5:-2} ))" -frames:v 1 "$D/sheet.jpg"
