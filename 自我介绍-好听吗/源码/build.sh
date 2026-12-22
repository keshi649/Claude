#!/usr/bin/env bash
# 从零做出《好听吗？》。四核机器上全程约四十分钟。
#   bash build.sh            全部
#   bash build.sh sound      只做其中一步：deps / hand / sound / picture / encode / check
set -euo pipefail
cd "$(dirname "$0")"
export BUILD="${BUILD:-$(cd .. && pwd)/build}"
OUT="${OUT:-$(cd .. && pwd)/好听吗.mp4}"
KBPS="${KBPS:-3850}"                       # 画面平均码率，成片约 90 MB
mkdir -p "$BUILD"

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
encode() {
  local v=(-c:v libx264 -preset slow -b:v "${KBPS}k" -maxrate 16M -bufsize 32M -pix_fmt yuv420p -profile:v high
    -x264-params aq-mode=3:bframes=5:ref=5:deblock=-1,-1 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv)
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
