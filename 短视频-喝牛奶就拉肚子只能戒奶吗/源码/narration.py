"""《喝牛奶就拉肚子，只能戒奶吗？》旁白稿 + 对话框台词 + 时间轴。

旁白有配音（CosyVoice 3 合成，见 narrate_cosy.py），字幕按配音的逐字时间一段段出现。
角色台词出在游戏对话框里，不配音，只有打字音。有音效和环境声，没有配乐。

用法：python3 narration.py      读 voice_cv3/ 里的配音（先运行 narrate_cosy.py 合成），写出 timeline.js / timeline.json

每一幕：(幕名, 开场留白秒数, [条目…], 收尾留白秒数)
条目：
  ('N', 编号, 句前停顿, 旁白[, 选项])   旁白：'|' 把一句切成几段字幕，'/' 把一段字幕排成两行，{…} 是高亮，'^' 是时间标记点（画面用它对齐动作）
                                       选项 {'nocap': True}：这句不出字幕（画面上有盖章之类代替）
  ('D', 编号, 句前停顿, 说话人, 台词)   游戏对话框：逐字打出（每秒 18 个字）+ 停留 0.45 秒
字幕里的数字写成阿拉伯数字，念的时候写成汉字（narrate_cosy.py 的 SAY）。
"""
import json
import os
import re
import subprocess
from difflib import SequenceMatcher

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VDIR = os.path.join(HERE, 'voice_cv3')
TYPE_CPS = 18.0      # 对话框每秒打出的字数
DIALOG_HOLD = 0.45   # 打完之后停留的秒数（有配音，旁白比字幕版慢，对话框就打得快一点、停得短一点）

SCENES = [
    ('hook', 0.0, [      # 开场不留白：盖章要在 3.5 秒以内
        ('N', 'h1', 0, '喝牛奶就拉肚子，|只能戒奶？'),
        ('D', 'd1', .02, '你', '对，我乳糖不耐受！'),
        ('N', 'h2', .02, '错，一杯多半没事！', {'nocap': True}),
        ('N', 'h3', .5, '浙大让一群健康的人|喝不同分量的乳糖，|自己不知道是多少：'),
        ('N', 'h4', .45, '{一杯奶}那么多，|100 个人里|只有 3 个闹肚子；|{四杯}，|就有 68 个。'),
        ('N', 'h5', .45, '为什么一杯没事，|四杯就不行？|答案，|藏在你七八岁那年。'),
    ], 0.5),
    ('scissors', 0.6, [
        ('N', 'n1', 0, '奶里的乳糖，|是两颗糖手拉手；|得用{小剪刀}剪开，|才能吸收。'),
        ('N', 'n2', .35, '婴儿靠喝奶活，|剪刀天天上班；|断了奶，|它就慢慢{下班}：|在中国，|到{七八岁}，|10 个孩子里|差不多 9 个下了班。'),
        ('N', 'n3', .4, '原始人断了奶，|一辈子再没喝过奶，|留着剪刀也没用。'),
        ('N', 'n4', .4, '剪不开的乳糖|滑进大肠，|细菌拿它{开饭}，|放出一肚子气：|胀、^咕噜、^拉。'),
        ('N', 'n5', .45, '可现在，|奶茶、^拿铁、^早餐奶，|到处都是奶；|你的肠胃没坏，|它只是还守着|{原始人的规矩}。'),
    ], 0.6),
    ('europe', 0.6, [
        ('N', 'e1', 0, '那一桶桶喝|都没事的人呢？|是欧洲人的一个突变：|剪刀{不下班}。'),
        ('N', 'e2', .4, '可它不是|喝奶喝出来的；|科学家推测，|是{饥荒和瘟疫}：|饿得只能喝奶时，|喝了就拉，|会要命。'),
    ], 0.6),
    ('cup', 0.6, [
        ('N', 'r1', 0, '你的剪刀|也没全走，|还剩一点，|大肠里的细菌|也帮着吃。'),
        ('N', 'r2', .4, '{一次一杯}，|忙得过来；|一口气灌一大瓶、|空着肚子喝，|就忙不过来了。'),
    ], 0.5),
    ('guide', 0.6, [
        ('N', 'g1', 0, '喝奶不闹肚子：'),
        ('N', 'g2', .45, '{一次一杯}；'),
        ('N', 'g3', .45, '跟着饭喝，|别{空腹}；'),
        ('N', 'g4', .45, '换成{酸奶}、{奶酪}，|或者零乳糖奶。'),
    ], 1.2),     # 第三行出齐以后，整张卡要停 ≥ 3 秒
    ('end', 0.6, [
        ('D', 'd3', 0, '你', '早饭配一杯，刚刚好！'),
        ('N', 'z1', .3, '评论区说说：|你喝奶|会闹肚子吗？'),
    ], 0.4),
    ('card', 0.0, [], 2.5),
]






STRIP = '，。、；：'     # 字幕段末尾去掉的标点（问号、感叹号、破折号保留）


def spoken(text):
    return re.sub(r'[|^{}/]', '', text)


def speech_span(file):
    """语音文件里真正发声的起止（秒）：超过峰值 1% 的第一个和最后一个采样"""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', file, '-ac', '1', '-ar', '24000', '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    x = np.abs(np.frombuffer(raw, np.float32))
    on = np.flatnonzero(x > x.max() * .01)
    return on[0] / 24000, on[-1] / 24000


def char_times(s, words, end):
    """s 每个字符开始发声的时间（相对语音文件开头）；标点、数字等没对上的字符取后面最近的时间"""
    t = [None] * (len(s) + 1)
    pos = 0
    for off, d, w in words:
        k = s.find(w, pos)
        if k < 0:
            continue
        for j in range(len(w)):
            t[k + j] = off + d * j / max(1, len(w))
        pos = k + len(w)
    t[len(s)] = end
    for i in range(len(s) - 1, -1, -1):
        if t[i] is None:
            t[i] = t[i + 1]
    return t


def cv3_words(s, chars):
    """配音的逐字时间 → 原文每个汉字的时间（[起点, 时长, 字]），对不上的字由 char_times 取后一个字的时间"""
    idx = [i for i, c in enumerate(s) if '一' <= c <= '鿿']
    sm = SequenceMatcher(a=[s[i] for i in idx], b=[c for c, _, _ in chars], autojunk=False)
    words = []
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            c, t0, t1 = chars[b + k]
            words.append([t0, t1 - t0, s[idx[a + k]]])
    return words


def build():
    t, scenes, lines = 0.0, [], []
    for name, lead, items, tail in SCENES:
        s0 = t
        t += lead
        for it in items:
            kind, lid, gap = it[0], it[1], it[2]
            t += gap
            if kind == 'N':
                raw = it[3]
                s = spoken(raw)
                vf = os.path.join(VDIR, 'n_' + lid)
                with open(vf + '.json', encoding='utf-8') as f:
                    chars = json.load(f)['chars']
                words = cv3_words(s, chars)
                v0, v1 = speech_span(vf + '.wav')
                v0, v1 = min(v0, chars[0][1]), max(v1, chars[-1][2])
                ct = char_times(s, words, v1)
                chunks, marks, k = [], [], 0
                for part in raw.split('|'):
                    k0 = k
                    for ch in part:
                        if ch == '^':
                            marks.append(round(t + ct[k] - v0, 3))
                        elif ch not in '{}/':
                            k += 1
                    chunks.append([round(t + ct[k0] - v0, 3), part.replace('^', '').rstrip(STRIP)])
                opt = it[4] if len(it) > 4 else {}
                lines.append(dict(id=lid, kind='N', scene=name, t0=round(t, 3), t1=round(t + v1 - v0, 3),
                                  text=re.sub(r'([\u4e00-\u9fff])(\d)', r'\1 \2', re.sub(r'[{}|^/]', '', raw)), chunks=[] if opt.get('nocap') else chunks, marks=marks,
                                  audio=os.path.relpath(vf + '.wav', HERE), a0=round(v0, 3)))
                t += v1 - v0
            else:
                n = len(it[4])
                lines.append(dict(id=lid, kind='D', scene=name, who=it[3], text=it[4], t0=round(t, 3),
                                  typed=round(t + n / TYPE_CPS, 3), t1=round(t + n / TYPE_CPS + DIALOG_HOLD, 3)))
                t += n / TYPE_CPS + DIALOG_HOLD
        t += tail
        scenes.append(dict(name=name, t0=round(s0, 3), t1=round(t, 3)))
    data = dict(duration=round(t, 2), scenes=scenes, lines=lines)
    with open(os.path.join(HERE, 'timeline.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, 'timeline.js'), 'w', encoding='utf-8') as f:
        f.write('// 由 narration.py 生成：每幕、每句旁白与对话框的起止时间（秒）和字幕分段。请勿手改。\n')
        f.write('window.TIMELINE = ' + json.dumps(data, ensure_ascii=False) + ';\n')
    for s in scenes:
        print(f"{s['name']:>9} {s['t0']:7.2f} → {s['t1']:7.2f}")
    print('总时长', data['duration'])


if __name__ == '__main__':
    build()
