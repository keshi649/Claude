#!/bin/bash
# 全部镜头的正式渲染（4 核 CPU，看机器快慢，两到四个小时；中断了重跑，已经渲好的帧会跳过）。
#   bash 渲染.sh            BPY 指向装了 bpy 的 python，PY 指向装了 numpy/opencv/OpenEXR 的 python
cd "$(dirname "$0")"; BPY=${BPY:-python}; PY=${PY:-python}; export YUAN_OUT=${YUAN_OUT:-$PWD/out}
r() { "$BPY" run.py "$@" 2>&1 | grep -v "Fra:\|Saved\|CUEW\|^$"; }
"$PY" sc2d.py moon firework sun earth --f all --out "$YUAN_OUT" --j 4
r gatebg --f all --spp 40 --scale 1
r gate --f all --spp 18 --scale 1
r tulou temple caisson port mooncake --f all --spp 40 --scale 1
r hotpot dumpling --f all --spp 26 --scale 1
r table lantern drum clay fish --f all --spp 14 --scale .75
r ink --f all --spp 12 --scale .75
r lotus tangyuan tea bowl --f all --spp 18 --scale .75
r wheel mirror bi lacquer roundel tile umbrella fan coin harvest --f all --spp 10 --scale .75
r steamer orange bike clock tunnel toy --f all --spp 10 --scale .75
