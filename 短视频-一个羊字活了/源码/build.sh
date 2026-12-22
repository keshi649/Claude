#!/bin/bash
# 一键生成《一个“羊”字活了》。只用 CPU；4 核机器上整片约 3 小时出头，绝大部分是渲染，断了再跑会接着渲。
# 用法：bash build.sh [宽=1440] [采样=5] [同时跑几个渲染=3]        快速看效果：bash build.sh 640 4 2
set -e
cd "$(dirname "$0")"; SRC=$PWD; W=${1:-1440}; SPP=${2:-5}; J=${3:-3}; O=$SRC/out; export WORK=$O; mkdir -p "$O"/{tex,fonts,audio,frames_$W}
need() { command -v "$1" > /dev/null || { echo "缺 $1：$2"; exit 1; }; }
need ffmpeg "apt-get install -y ffmpeg"; need fluidsynth "apt-get update && apt-get install -y --no-install-recommends fluidsynth fluid-soundfont-gm"
# 1. python 环境（Blender 以 bpy 包的形式装进来，不用装软件）
if [ ! -x "$O/venv/bin/python" ]; then python3 -m venv "$O/venv"; "$O/venv/bin/pip" install -q bpy==5.3.1 numpy scipy scikit-image shapely pycairo opencv-python-headless fonttools brotli; fi
PY=$O/venv/bin/python; export PY
# 2. 字体（都是 SIL OFL，可以商用；不放进仓库）：马善政毛笔楷书写“羊”、落款和印章，思源宋体刻活字
if [ ! -f "$O/fonts/noto-serif-sc-900.ttf" ]; then
  mkdir -p "$O/dl/x"
  for p in ma-shan-zheng noto-serif-sc; do curl -sSfL --max-time 120 -o "$O/dl/$p.tgz" "https://registry.npmjs.org/@fontsource/$p/-/$p-5.3.2.tgz"; done
  tar xzf "$O/dl/ma-shan-zheng.tgz" -C "$O/dl/x" --strip-components=2 package/files/ma-shan-zheng-chinese-simplified-400-normal.woff2
  for w in 700 900; do tar xzf "$O/dl/noto-serif-sc.tgz" -C "$O/dl/x" --strip-components=2 package/files/noto-serif-sc-chinese-simplified-$w-normal.woff2; done
  "$PY" -I -c 'import sys, glob, os
from fontTools.ttLib import TTFont
for p in glob.glob(sys.argv[1]+"/*.woff2"): f = TTFont(p); f.flavor = None; f.save("%s/%s-%s.ttf" % (sys.argv[2], os.path.basename(p).split("-chinese")[0], p.split("-")[-2]))' "$O/dl/x" "$O/fonts"
fi
# 3. 小羊的网格、贴图（全是代码算出来的）
[ -f "$O/lamb.npz" ] || "$PY" lamb.py "$O/lamb.npz" .0062
[ -f "$O/lamb_lo.npz" ] || "$PY" lamb.py "$O/lamb_lo.npz" .011
if [ ! -f "$O/tex/ink_time.png" ]; then
  "$PY" tex.py "$O/tex" & "$PY" tex_silk.py "$O/tex" & "$PY" tex_lac.py "$O/tex" & wait
  "$PY" ink_lamb.py "$O"; "$PY" tex_ink.py "$O/tex" "$O/fonts/ma-shan-zheng-400.ttf" flow; "$PY" tex_ink.py "$O/tex" "$O/fonts/ma-shan-zheng-400.ttf" paint
fi
# 4. 配乐和音效（时间全从 tl.py 来）
"$PY" score.py "$O/audio"
# 5. 渲染（能断点续渲）→ 后期 → 成片、封面
bash render.sh "$O/frames_$W" "$W" "$SPP" 1 "$J"
"$PY" post.py "$O/frames_$W" "$O" "$O/一个羊字活了.mp4" "$O/audio/mix.wav"
COVER=1 "$PY" film.py "$O/cover" 512 512 1920 24
"$PY" cover.py "$O/cover" "$O" "$O/封面.jpg"
echo "好了：$O/一个羊字活了.mp4、$O/封面.jpg"
