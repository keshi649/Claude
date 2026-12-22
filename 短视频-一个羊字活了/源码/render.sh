#!/bin/bash
# 渲染全片：bash render.sh 输出目录 宽 采样 [步长] [同时跑几个]。断了再跑一遍就行，渲好的帧会跳过。
# 环境变量：PY（装了 bpy 的 python）、WORK（工作目录：lamb.npz、tex/、fonts/）、ONLYCHUNK（只渲第几批，如 "7 8"）
cd "$(dirname "$0")"; OUT=$1; W=$2; SPP=$3; STEP=${4:-1}; J=${5:-2}; PY=${PY:-python3}; mkdir -p "$OUT"
# 按“镜头里同时看得见几段布景”分批，每批装的东西最少；1586~1623 是片尾那个镜头（帧号减 1000）
CH=(0:31 32:75 76:118 119:150 151:196 197:241 242:256 257:311 312:359 360:366 367:407 408:456 457:503 504:562 563:599 1586:1623)
# 步长大于 1 时，每批的起点对齐到步长的倍数，免得漏帧
i=0; for c in "${CH[@]}"; do i=$((i+1)); a=${c%:*}; b=${c#*:}; [ -n "$ONLYCHUNK" ] && [[ " $ONLYCHUNK " != *" $i "* ]] && continue; a=$(( (a+STEP-1)/STEP*STEP )); echo "$i $a $b"; done |
xargs -P "$J" -L 1 bash -c 'SKIP=1 THREADS='"$(( $(nproc)/J ))"' '"$PY"' film.py "'"$OUT"'" $1 $2 '"$W $SPP $STEP"' > "'"$OUT"'/log_$0.txt" 2>&1; echo "第 $0 批（$1~$2）完，返回码 $?"'
