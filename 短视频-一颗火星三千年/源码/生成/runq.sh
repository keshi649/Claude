#!/bin/bash
# 出图队列：依次处理 queue/*.json；有 queue/stop 就停
cd /home/user/gen
while [ ! -e queue/stop ]; do
  f=$(ls queue/*.json 2>/dev/null | head -1)
  if [ -z "$f" ]; then sleep 3; continue; fi
  if ps -eo args | grep -qE "^venv/bin/python (gen_img|gen_vid|gen_music)"; then sleep 2; continue; fi
  echo "== $f $(date +%T)"; venv/bin/python gen_img.py "$f" 2>&1 | grep -E "s$|Error"; mv "$f" queue/done/
done
