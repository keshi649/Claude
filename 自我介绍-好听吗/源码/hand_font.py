"""把 Long Cang 手写体（SIL OFL 许可）里便条要用的那几十个字拼成一个小字体。
  python3 -I hand_font.py 解压后的 @fontsource/long-cang 目录 输出.ttf
"""
import glob
import os
import sys
from fontTools.merge import Merger
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

TEXT = "昨晚睡不着，和 Claude 聊了一会儿。后来睡着了…0123456789月日"
src, out = sys.argv[1:3]
need, parts = set(TEXT) - {" "}, []
for f in sorted(glob.glob(os.path.join(src, "files", "*.woff2"))):
    font = TTFont(f)
    have = need & {chr(c) for c in font.getBestCmap()}
    if not have:
        continue
    o = Options()
    o.layout_features, o.hinting, o.flavor = [], False, None
    o.drop_tables += ["GSUB", "GPOS", "GDEF", "vhea", "vmtx", "DSIG"]
    s = Subsetter(o)
    s.populate(unicodes=[ord(c) for c in have])
    s.subset(font)
    font.flavor = None
    parts.append(f"{out}.{len(parts)}.part")
    font.save(parts[-1])
    need -= have
Merger().merge(parts).save(out)
for p in parts:
    os.remove(p)
print("手写体拼好了，缺的字：", "".join(sorted(need)) or "没有")
