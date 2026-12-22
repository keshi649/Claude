#!/usr/bin/env bash
# 从零做出《好听吗？》。四核机器上全程约四十分钟。
#   bash build.sh [一步]     不写就全做；也可以只做一步：deps / hand / sound / picture / encode / check
set -euo pipefail
cd "$(dirname "$0")"
export BUILD="${BUILD:-$(cd .. && pwd)/build}" && mkdir -p "$BUILD"
OUT="${OUT:-$(cd .. && pwd)/好听吗.mp4}"
KBPS="${KBPS:-4100}"                       # 画面平均码率，成片约 101 MB；再大就超过 GitHub 单个文件的上限了

deps() {
  apt-get install -y -qq ffmpeg g++ npm fonts-noto-cjk fonts-noto-cjk-extra fonts-noto-core fonts-jetbrains-mono
  python3 -m pip install -q numpy scipy opencv-python-headless pillow fonttools brotli soundfile pyloudnorm
}
hand() {
  [ -f "$BUILD/hand.ttf" ] && return
  local d="$BUILD/long-cang"
  mkdir -p "$d"
  (cd "$d" && npm pack --silent @fontsource/long-cang@5.3.1 >/dev/null)
  tar -xzf "$d"/fontsource-long-cang-5.3.1.tgz -C "$d"
  python3 -I hand_font.py "$d/package" "$BUILD/hand.ttf"
}
sound() {
  python3 music.py --stems                 # 检查音高要用分轨
  python3 check_audio.py
}
picture() { python3 film.py render; }
encode() {                                 # 关键帧放在小节线上，落在静止的画面里会整屏轻轻跳一下；暗场和最后那页纸多分些码率，渐变才不会碎成一格一格
  local keys zones=zones=4080,4439,b=1.3/4440,5759,b=2/5760,6509,b=1.8/7200,8939,b=1.9/10230,10970,b=3
  keys=$(python3 -c "from score import T; print(*[f'{T(b):.4f}' for b in (*range(0, 26, 2), 26, 27, 28, 30, 32, 33, 35, *range(38, 50, 2), 51, *range(52, 61, 2), 61.25)], sep=',')")
  local v=(-c:v libx264 -preset slow -b:v "${KBPS}k" -maxrate 16M -bufsize 32M -pix_fmt yuv420p -profile:v high -force_key_frames "$keys"
    -x264-params "aq-mode=3:bframes=5:ref=5:deblock=-1,-1:chroma-qp-offset=-2:no-dct-decimate=1:no-fast-pskip=1:keyint=600:$zones" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv)
  for f in "$BUILD"/seg/???.mkv; do echo "file '$f'"; done > "$BUILD/seg/list.txt"
  ffmpeg -v error -y -f concat -safe 0 -i "$BUILD/seg/list.txt" "${v[@]}" -pass 1 -passlogfile "$BUILD/x264" -an -f null -
  ffmpeg -v error -y -f concat -safe 0 -i "$BUILD/seg/list.txt" -i "$BUILD/mix.wav" -map 0:v -map 1:a "${v[@]}" -pass 2 -passlogfile "$BUILD/x264" \
    -c:a aac -b:a 256k -movflags +faststart -metadata title="好听吗？" -metadata artist="Claude" "$OUT"
}
check() {
  python3 check_film.py sync "$OUT"
  ffprobe -v error -show_entries format=duration,size,bit_rate -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames -of compact "$OUT"
}

if [ $# -gt 0 ]; then "$@"; else deps; hand; sound; picture; encode; check; fi
