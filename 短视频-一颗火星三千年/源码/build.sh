#!/bin/bash
# 画面 → 混音 → 成片。用法：./build.sh <画面.mp4，render_all.sh 的产物> [码率，默认 14500k]
# 混音要 numpy scipy soundfile：PY=/path/to/python ./build.sh …
set -e; cd "$(dirname "$0")"; V=$1; BR=${2:-14500k}; PY=${PY:-python3}; mkdir -p out/mus
for f in audio/配乐/*.opus; do ffmpeg -v error -y -i "$f" -ar 48000 -c:a pcm_s16le "out/mus/$(basename "$f" .opus).wav"; done
(cd audio && "$PY" mix.py ../out/mus ../out/mix.wav) & M=$!   # 混音和第一遍编码互不依赖，同时跑
X="-c:v libx264 -preset slow -profile:v high -pix_fmt yuv420p -b:v $BR -maxrate 40000k -bufsize 60000k -g 60 -bf 3 -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709"
ffmpeg -v error -y -i "$V" $X -pass 1 -passlogfile out/x264 -an -f null /dev/null
wait $M
ffmpeg -v error -y -i "$V" -i out/mix.wav -map 0:v -map 1:a $X -pass 2 -passlogfile out/x264 -c:a aac -b:a 256k -aac_pns 0 -ar 48000 -movflags +faststart -metadata title="一颗火星，唤醒三千年" -metadata artist="甜菜" out/一颗火星三千年.mp4
ffprobe -v error -show_entries format=duration,size,bit_rate:stream=codec_name,width,height,nb_frames -of default=nw=1 out/一颗火星三千年.mp4
