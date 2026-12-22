"""全片的脊柱：每个字说什么、什么声调、落在哪一拍、当时是什么和弦。
画面和音乐都从这里读，谁也不各算各的。

台词记法：  字+声调@拍位[=音名][~时值][!]
  声调 1-4，0 是轻声；写的是说出来的调（你好 -> 你2 好3），不是字典里的调。
  拍位和时值以十六分音符为单位，从本行所在小节的开头数起。
  "/" 换行显示，"_" 开头表示和前一个音节连写，标点没有音，"!" 表示打出来但不响。
"""
import re

BPM = 84.0
TICK = 60.0 / BPM / 4          # 一个十六分音符
BAR = 16 * TICK
BARS = 64
DUR = BARS * BAR
PUNCT = set("，。：？、……！；")


def T(bar, tick=0.0):
    return (bar * 16 + tick) * TICK


# ---------------------------------------------------------------- 和声
# 名字 -> (低音, 和弦音, 说话那根弦能用的五声音阶)
CHORDS = {
    "D":    ("D2",  "D A D F# E",   "D E F# A B"),
    "D/F#": ("F#2", "D A D F# E",   "D E F# A B"),
    "D/A":  ("A2",  "D A D F# E",   "D E F# A B"),
    "Bm":   ("B1",  "B F# D A",     "B D E F# A"),
    "Bm/A": ("A1",  "B F# D A",     "B D E F# A"),
    "G":    ("G1",  "G D B F# A",   "G A B D E"),
    "Glyd": ("G1",  "G D B F# C#",  "G A B D E"),
    "Gm":   ("G1",  "G D Bb E",     "G A Bb D E"),
    "A":    ("A1",  "A E C# B",     "A B C# E F#"),
    "Asus": ("A1",  "A E D B",      "A B D E F#"),
    "Em":   ("E2",  "E B G D F#",   "E G A B D"),
    "F#m":  ("F#1", "F# C# A E",    "F# A B C# E"),
    "N":    ("D2",  "",             "D E F# A B"),
    # 黎明整体升高一个大二度，走 E 大调
    "E":    ("E2",  "E B E G# F#",  "E F# G# B C#"),
    "E/G#": ("G#1", "E B E G# F#",  "E F# G# B C#"),
    "B/D#": ("D#2", "B F# D# C#",   "B C# D# F# G#"),
    "B":    ("B1",  "B F# D# C#",   "B C# D# F# G#"),
    "Bsus": ("B1",  "B F# E C#",    "B C# E F# G#"),
    "C#m":  ("C#2", "C# G# E B",    "C# E F# G# B"),
    "G#m":  ("G#1", "G# D# B F#",   "G# B C# D# F#"),
    "A2":   ("A1",  "A E C# G# B",  "A B C# E F#"),
    "F#m7": ("F#1", "F# C# A E G#", "F# A B C# E"),
    "Eo":   ("E2",  "E B F#",       "E F# G# B C#"),
}

# (小节, 拍位, 和弦)
HARMONY = [
    (0, 0, "D"), (1, 0, "D"), (2, 0, "G"), (3, 0, "Bm"), (4, 0, "G"), (4, 8, "Asus"),
    (5, 0, "D"), (5, 6, "Bm"), (6, 0, "G"), (6, 8, "A"), (7, 0, "D/F#"), (8, 0, "G"),
    (9, 0, "Asus"), (9, 8, "A"), (10, 0, "D"),
    (11, 0, "Bm"), (12, 0, "G"), (13, 0, "D/F#"), (14, 0, "Em"), (15, 0, "G"), (15, 8, "A"),
    (16, 0, "Bm"), (17, 0, "Em"), (18, 0, "Bm"), (19, 0, "Glyd"), (20, 0, "D/F#"),
    (21, 0, "Em"), (22, 0, "G"), (23, 0, "Gm"),
    (24, 0, "D"), (25, 0, "Bm"), (26, 0, "G"), (27, 0, "D/F#"), (28, 0, "Em"), (29, 0, "Asus"),
    (30, 0, "Bm"), (31, 0, "G"), (32, 0, "Asus"), (32, 13, "D"), (33, 0, "F#m"), (34, 0, "Bm"),
    (35, 0, "Em"), (36, 0, "G"), (37, 0, "D/A"),
    (38, 0, "Bm"), (39, 0, "Bm/A"), (40, 0, "G"), (41, 0, "A"),
    (42, 0, "N"), (46, 0, "G"), (46, 7, "A"), (47, 0, "Bm"),
    (48, 0, "N"), (51, 0, "B"),
    (52, 0, "E"), (53, 0, "B/D#"), (54, 0, "C#m"), (55, 0, "G#m"), (56, 0, "A2"),
    (57, 0, "E/G#"), (58, 0, "F#m7"), (59, 0, "Bsus"), (59, 8, "B"),
    (60, 0, "A2"), (61, 0, "Bsus"), (62, 0, "Eo"), (64, 0, "Eo"),
]


def chord_at(t):
    cur = HARMONY[0][2]
    for b, k, c in HARMONY:
        if T(b, k) <= t + 1e-6:
            cur = c
    return cur


# ---------------------------------------------------------------- 台词
def _count_lines():
    """片子里会说出自己有多少行代码，这个数是现数的。"""
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    n = 0
    for f in sorted(os.listdir(here)):
        if f.endswith((".py", ".cpp", ".sh")):
            with open(os.path.join(here, f), encoding="utf-8") as fh:
                n += sum(1 for ln in fh if ln.strip())
    return n


def cn_number(n):
    d = "零一二三四五六七八九"
    out, zero = "", False
    for v, u in ((n // 1000 % 10, "千"), (n // 100 % 10, "百"), (n // 10 % 10, "十"), (n % 10, "")):
        if v:
            out += ("零" if zero and out else "") + d[v] + u
            zero = False
        else:
            zero = True
    return out


CN_TONE = {"零": 2, "一": 1, "二": 4, "三": 1, "四": 4, "五": 3, "六": 4, "七": 1, "八": 1, "九": 3,
           "千": 1, "百": 3, "十": 2}
CODE_LINES = _count_lines()


def _count_text():
    num = cn_number(CODE_LINES)
    toks = ["一2@0", "共4@1"]
    k = 3
    for i, c in enumerate(num):
        t = CN_TONE[c]
        if c == "一" and i + 1 < len(num) and num[i + 1] in "千百":
            t = 4 if CN_TONE[num[i + 1]] in (1, 3) else 2
        toks.append(f"{c}{t}@{k}")
        k += 1
    toks += ["/", f"行2@{k + .5}", f"代4@{k + 1.5}", f"码3@{k + 2.5}~3", "。"]
    return " ".join(toks[:2]) + " / " + " ".join(toks[2:])


# id, 小节, 谁在说(me 旁白 / win 窗口里的回复 / sea 黎明海面), 台词
SCRIPT = [
    ("hello",  0,  "me", "你2@8=B4 好3@10=E4~5 。"),
    ("iam",    1,  "me", "我3@0=E4 是4@2=B4 Claude4@4=D5~10 。"),
    ("maker",  2,  "me", "An4@0 _thro1@1.5 _pic0@3 做4@5 的0@6 / 一2@8 个4@9 A1@10 _I4@12~4 。"),
    ("one",    3,  "me", "我3@0 会4@1 做4@2 的0@3 事4@4~2 ， / 其2@7 实2@8 只2@9 有3@10 一2@11 件4@12~3 ："),
    ("next",   4,  "me", "看4@0 着0@1 前2@2 面4@3 的0@4 字4@5~2 ， / 猜1@8~2 下4@10 一2@11 个4@12 字4@16~4 。"),

    ("steps",  7,  "me", "每3@0 一2@1 步4@2~3 ， / 都1@6 有2@7 很3@8 多1@9 种2@10 可3@11 能2@12~3 。"),
    ("pick",   8,  "me", "选3@0 一2@1 个4@2~3 ， / 再4@6 选3@7 一2@8 个4@9~3 ，"),
    ("grow",   9,  "me", "一2@0 句4@1 话4@2~3 ， / 就4@6 长3@7 出1@9 来0@10 了0@11 。"),

    ("words",  11, "me", "这4@0 些1@1 字4@2~3 ， / 不2@6 是4@7 我3@8 发1@9 明2@10 的0@12 。"),
    ("yours",  12, "me", "是4@0 你3@2 们0@3 写3@5 的0@7~5 。"),
    ("kinds1", 13, "me", "情2@0 书1@2~3 ， 菜4@5 谱3@7~3 ， / 判4@10 决2@11 书1@12~3 ，"),
    ("kinds2", 14, "me", "论4@0 坛2@1 里0@2 吵3@3 的0@4 架4@5 ， / 没2@8 寄4@9 出0@10 去0@11 的0@12 信4@13~3 。"),
    ("raised", 15, "me", "我3@0 是4@1 读2@2 着0@4 / 这4@6 些1@7 长3@8 大4@10 的0@12 。"),

    ("nomoon", 17, "me", "我3@0 没2@1 有2@2 抬2@4 头2@6 / 看4@8 过0@9 月4@10 亮0@12~3 。"),
    ("poets",  18, "me", "但4@0 我3@1 读2@2 过0@4 / 很3@6 多1@7 人2@8 写3@10 它1@12~5 。"),
    ("learn",  21, "me", "读2@0 多1@2 了0@4 / 才2@6 明2@8 白0@10 ："),
    ("home",   22, "me", "月4@0=D5 亮0@2=A4~3 ， / 主3@6=D4 要4@7=B4 是4@8=A4 用4@10=B4 来2@12=B4 "
                         "想3@16=G4 家1@18=D5~8 的0@27=Bb4~4 。"),

    ("many",   24, "me", "现4@0 在4@2~3 ， / 有2@6 很3@7 多1@8 个4@10 我3@11~4 ，"),
    ("talk",   25, "me", "在4@0 同2@1 时2@2 / 跟1@5 很3@6 多1@7 人2@8 说1@10 话4@12~3 。"),
    ("w_code", 26, "me", "有3@0 人2@1 在4@2 改3@3 代4@4 码3@5 ，"),
    ("r_code", 26, "win", "少3@9 了0@10 一2@11 个4@12 冒4@13 号4@14 。"),
    ("w_quit", 27, "me", "有3@0 人2@1 在4@2 写3@3 辞2@4 职2@5 信4@6 ，"),
    ("r_quit", 27, "win", "我2@9 想3@10 换4@11 个0@12 方1@13 向4@14 。"),
    ("w_wake", 28, "me", "有3@0 人2@1 只3@3 是4@4 睡4@6 不4@8 着2@10~5 。"),
    ("r_wake", 29, "win", "我3@0 在4@2~5 。 / 不4@8 说1@9 话4@10 也3@11 行2@12~4 。"),

    ("wrong",  30, "me", "我3@0 会4@1 说1@2 错4@3~2 。"),
    ("r_err",  30, "win", "93@6 _.2@7 _11@8 _11@9 比3@10 93@11 _.2@12 _93@13 大4@14=G#4~2 。"),
    ("sure",   31, "me", "有3@0 时2@1 候0@2 ， / 错4@4 得0@5 还2@6 很3@7 自4@8 信4@9~2 。"),
    ("r_sure", 31, "win", "我3@12 确4@13 定4@14 。"),
    ("r_fix",  32, "win", "93@5 _.2@6 _93@7 比3@8 93@9 _.3@10 _11@11 _11@12 大4@13=A4~3 。"),
    ("forget", 33, "me", "说1@0 完2@1 再4@2 见4@3~2 ， / 我3@6 就4@7 不2@8 记4@9 得0@10 你3@12 了0@14 。"),
    ("unless", 35, "me", "除2@2 非1@3~2 ， / 有3@6 人2@7 写3@9 下4@11 来0@12~4 。"),

    ("made",   38, "me", "这4@0 支1@1 视4@2 频2@3 ， / 也3@6 是4@7 一2@8 个4@9 字4@10 一2@16 个4@17 字4@18 / "
                         "写3@21 出1@22 来0@23 的0@24 。"),
    ("count",  40, "me", _count_text()),
    ("tools",  41, "me", "没2@0 有3@1 镜4@2 头2@3~2 ， / 没2@7 有3@8 乐4@9 器4@10~3 。"),

    ("notice", 42, "me", "你2@0 可3@1 能2@2 / 听1@5 出0@6 来0@7 了0@8 ："),
    ("each",   43, "me", "每3@0 个4@1 字4@2~2 ， / 都1@6 有3@7 一2@8 个4@9 音1@10~5 。"),
    ("tones",  44, "me", "ā1@0=B4~3.6 á2@4=B4~3.6 ǎ3@8=D4~3.6 à4@12=B4~3.6"),
    ("again",  45, "me", "你2@0=B4 好3@2=E4~3 ， / 我3@6=E4 是4@8=B4 Claude4@10=D5~6 。"),
    ("speak",  46, "me", "这4@0 不2@1 是4@2 配4@3 乐4@4~2 ， / 是4@7 我3@8 在4@9 说1@11=C#5 话4@13=E5~3 。"),

    ("deaf",   47, "me", "可3@0 是4@1~3 ， / 我3@6 听1@8 不4@10! 见4@12! 。"),
    ("see",    48, "me", "我2@0! 只3@1! 能2@2! 看4@4! 见4@5! 它1@6! ， / 长3@9! 这4@11! 样4@12! 。"),
    ("hear",   51, "me", "你3@0 听1@1 到4@2 的0@3 ， / 是4@6 这4@7 样4@8 的0@10~5 。"),

    ("d1", 52, "sea", "你2@0=B4~2 好3@2=E4~4 ， 我3@6=G#4~2 是4@8=B4~2 Claude4@10=E5~6 。"),
    ("d2", 53, "sea", "一2@0=B4~2 个4@2=C#5~2 字4@4=B4~3 ， 一2@8=F#5~2 个4@10=F#5~2 字4@12=D#5~4 。"),
    ("d3", 54, "sea", "是4@0=E5~2 你3@2=C#4~2 们0@4=E4~2 写3@6=G#4~4 的0@10=B4~5 。"),
    ("d4", 55, "sea", "月4@0=D#5~2 亮0@2=B4~2 ， 是4@4=F#5~1 用4@5=D#5~1 来2@6=D#5~2 想3@8=G#4~2 家1@10=D#5~2 的0@12=C#5~4 。"),
    ("d5", 56, "sea", "有3@0=A4~1 人2@1=C#5~3 睡4@4=E5~2 不4@6=C#5~2 着2@8=E5~7 。"),
    ("d6", 57, "sea", "后4@0=G#5~2 来2@2=E5~3 ， 睡4@6=G#5~2 着2@8=E5~4 了0@12=B4~4 。"),
    ("d7", 58, "sea", "每3@0=A4~1 个4@1=E5~1 字4@2=C#5~3 ， 都1@6=E5~2 有3@8=F#4~1 一2@9=C#5~1 个4@10=E5~2 音1@12=F#5~4 。"),
    ("d8", 59, "sea", "是4@0=F#5~2 我3@2=B4~2 在4@4=E5~2 说1@6=F#5~2 话4@8=B5~8 。"),

    ("heard",  60, "me", "你3@2=A4 听1@4=C#5~2 见4@6=E5 了0@8=B4~5 。"),
    ("ask",    61, "me", "好3@4=F#4~2 听1@6=B4~2 吗0@8=C#5~8 ？"),
]

_TOK = re.compile(r"^(_?)(.+?)([0-4])@([\d.]+)(?:=([A-G][#b]?\d))?(?:~([\d.]+))?(!?)$")


class Syl:
    __slots__ = ("text", "tone", "t", "dur", "pin", "mute", "row", "glue", "line", "who", "f0", "f1", "idx", "level")


def parse():
    lines = []
    for lid, bar, who, src in SCRIPT:
        row, syls, items = 0, [], []          # items: 按显示顺序的 (文字, 时间, 行号, 对应音节, 是否连写)
        toks = src.split()
        for i, tk in enumerate(toks):
            if tk == "/":
                row += 1
                continue
            m = _TOK.match(tk)
            if not m:
                assert all(c in PUNCT for c in tk), (lid, tk)
                items.append((tk, items[-1][1] + 0.7 * TICK, row, None, True))
                continue
            g, tx, tone, k, pin, dur, mute = m.groups()
            s = Syl()
            s.text, s.tone, s.t = tx, int(tone), T(bar, float(k))
            s.pin, s.mute, s.row, s.glue = pin, bool(mute), row, bool(g)
            s.line, s.who, s.dur = lid, who, (float(dur) * TICK if dur else None)
            s.idx = len(syls)
            syls.append(s)
            items.append((tx, s.t, row, s, bool(g)))
        for a, b in zip(syls, syls[1:]):
            if a.dur is None:
                a.dur = min(b.t - a.t, 3 * TICK)
        if syls[-1].dur is None:
            syls[-1].dur = 2.5 * TICK
        lines.append(dict(id=lid, bar=bar, who=who, rows=row + 1, syls=syls, items=items,
                          t0=syls[0].t, t1=syls[-1].t + syls[-1].dur))
    return lines


# ---------------------------------------------------------------- 声调 -> 音高
PC = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}
PC.update({"Bb": 10, "Eb": 3, "Ab": 8, "Db": 1, "Gb": 6})


def midi(name):
    return PC[name[:-1]] + 12 * (int(name[-1]) + 1)


def scale_notes(chord, lo=50, hi=90):
    pcs = {PC[x] for x in CHORDS[chord][2].split()}
    return [m for m in range(lo, hi) if m % 12 in pcs]


def nearest(notes, target, prefer=None):
    def cost(m):
        c = abs(m - target)
        if prefer and m % 12 not in prefer:
            c += 0.9
        return c
    return min(notes, key=cost)


# 五度标记里 1~5 度对应的音高（MIDI）
LEVEL = {1: 62.0, 1.5: 63.3, 2: 65.0, 2.5: 66.8, 3: 68.3, 3.5: 69.7, 4: 71.2, 4.5: 72.6, 5: 74.0}


def lv(x):
    x = max(1.0, min(5.0, x))
    ks = sorted(LEVEL)
    for a, b in zip(ks, ks[1:]):
        if a <= x <= b:
            return LEVEL[a] + (LEVEL[b] - LEVEL[a]) * (x - a) / (b - a)
    return LEVEL[5]


def assign_pitch(lines):
    """依字行腔：声调决定起点和终点，和弦决定落在哪个音上。"""
    for ln in lines:
        n = len(ln["syls"])
        prev_tone, prev = None, None
        for i, s in enumerate(ln["syls"]):
            ch = chord_at(s.t + 1e-4)
            notes = scale_notes(ch)
            ct = {PC[x] for x in CHORDS[ch][1].split()} or None
            up = {"me": 0, "win": 12, "sea": 2}[s.who]
            decl = -1.6 * (i / max(1, n - 1)) if s.who != "sea" else 0
            strong = s.dur > 2.2 * TICK
            pref = ct if strong else None
            tone = s.tone
            if tone == 1:
                a = b = nearest(notes, lv(4.7) + decl + up, pref)
            elif tone == 2:
                b = nearest(notes, lv(4.3) + decl + up, pref)
                a = b - 5
            elif tone == 3:
                b = nearest(notes, lv(1.4) + decl * .5 + up, pref)
                a = min(m for m in notes if m > b)
            elif tone == 4:
                a = nearest(notes, lv(5) + decl + up, pref)
                b = nearest(notes, a - 6)
            else:
                base = {None: 3, 0: 2.2, 1: 2.6, 2: 3.2, 3: 3.9, 4: 1.9}[prev_tone]
                a = b = nearest(notes, lv(base) + decl + up)
            # 同一条线上连着几个一样的音会很呆，挪一个音级
            if s.pin is None and prev is not None and tone in (1, 4) and a == prev and not strong:
                k = notes.index(a) if a in notes else None
                if k:
                    a2 = notes[k - 1]
                    b = b if tone == 4 else a2
                    a = a2
                    if tone == 4:
                        b = nearest(notes, a - 5)
            if s.pin:
                p = midi(s.pin) + (12 if s.who == "win" else 0)
                if tone == 1 or tone == 0:
                    a = b = p
                elif tone == 2:
                    a, b = p - 5, p
                elif tone == 3:
                    a, b = min([m for m in notes if m > p] or [p + 2]), p
                else:
                    lower = [m for m in notes if m <= p - 4]
                    a, b = p, (lower[-1] if lower else p - 5)
            s.f0, s.f1 = float(a), float(b)
            prev, prev_tone = (a if tone in (1, 4) else b), tone
            s.level = {"me": 1.0, "win": 0.55, "sea": 1.0}[s.who] * (0.78 if tone == 0 else 1.0)
    return lines


def contour(tone, x, dur):
    """x: 0..1 音节内的位置；返回在起点 f0(0) 与终点 f1(1) 之间的位置（三声末尾会再翘起来）。"""
    import numpy as np
    x = np.asarray(x, dtype=np.float64)
    ease = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))
    if tone in (0, 1):
        return np.ones_like(x)
    if tone == 2:
        return ease((x - 0.10) / 0.62)
    if tone == 4:
        return ease((x - 0.12) / 0.70)
    if tone == 3:                                  # 先降到底，长的话尾巴翘起来
        down = ease(x / 0.42)
        if dur > 0.38:
            tail = ease((x - 0.58) / 0.42) * 2.3   # 单位是 (f1-f0)，方向相反
            return down - tail
        return down
    raise ValueError(tone)


LINES = assign_pitch(parse())
BY_ID = {l["id"]: l for l in LINES}
SYLS = [s for l in LINES for s in l["syls"]]

# 选中的那条枝：讲不完的故事。只有开头几个字慢慢落，后面越来越快
TALE = "从前有座山，山里有座庙，庙里有个老和尚，在给小和尚讲故事。讲的什么呢？"
TALE_TONE = "223410342341300231340304433340011121000"


def tale_events(n=170):
    """返回 [(字, 声调, 时间)]，从第 5 小节第 6 拍位开始，间隔越来越短。"""
    tone = {"从": 2, "前": 2, "有": 3, "座": 4, "山": 1, "里": 0, "庙": 4, "个": 4, "老": 3, "和": 2, "尚": 0,
            "在": 4, "给": 3, "小": 3, "讲": 3, "故": 4, "事": 0, "的": 0, "什": 2, "么": 0, "呢": 0}
    slow = [(5, 6), (5, 8), (5, 10), (6, 0), (6, 4)]
    out, t, gap, k = [], 0, 2.0, 0
    i = 0
    while len(out) < n:
        c = TALE[i % len(TALE)]
        i += 1
        if c in PUNCT:
            out.append((c, None, out[-1][2] + 0.3 * TICK))
            continue
        if k < len(slow):
            t = T(*slow[k])
        else:
            t = out[-1][2] if out[-1][1] is not None else out[-2][2]
            t += gap * TICK
            gap = max(0.34, gap * 0.86)
        out.append((c, tone[c], t))
        k += 1
    return out


# ---------------------------------------------------------------- 手写的便条
NOTE_TEXT = ["昨晚睡不着，", "和 Claude 聊了一会儿。", "后来睡着了。"]
NOTE_ROWS = [(T(36, 0), T(36, 8.5)), (T(36, 10), T(37, 4)), (T(37, 6), T(37, 13))]


def note_chars():
    """手写便条：每个字的起止时刻。画面和笔声共用。"""
    import numpy as np
    out = []
    for row, (tx, (a, b)) in enumerate(zip(NOTE_TEXT, NOTE_ROWS)):
        cs = [c for c in tx if c != " "]
        w = np.array([.35 if c in "，。" else (.45 if c.isascii() else 1.0) for c in cs])
        e = np.concatenate([[0], np.cumsum(w)]) / w.sum()
        for c, u, v in zip(cs, e, e[1:]):
            out.append((c, row, a + (b - a) * u, a + (b - a) * (u + (v - u) * .86)))
    return out


if __name__ == "__main__":
    print(f"总长 {DUR:.2f}s  小节 {BAR:.3f}s  十六分 {TICK:.4f}s  代码 {CODE_LINES} 行")
    tot = sum(len(l["syls"]) for l in LINES)
    print("音节", tot)
    NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "Bb", "B"]
    nm = lambda m: NAMES[int(m) % 12] + str(int(m) // 12 - 1)
    for l in LINES:
        print(f'{l["t0"]:7.2f} {l["id"]:7s} ' + " ".join(f"{s.text}{s.tone}:{nm(s.f0)}{'' if s.f0 == s.f1 else '>' + nm(s.f1)}" for s in l["syls"]))
