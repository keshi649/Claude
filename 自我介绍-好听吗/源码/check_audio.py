"""看不见的声音，只好画出来看。python3 check_audio.py 输出频谱图、响度曲线和音高核对。"""
import os, sys
import numpy as np
import soundfile as sf
import cv2
from concurrent.futures import ProcessPoolExecutor
import score as K
from score import T, BAR, DUR

B = os.environ.get("BUILD", "../build")
SR = 48000


def logspec(x, hop=960, n=8192, fmin=40, fmax=12000, bins=360):
    w = np.hanning(n)
    m = (len(x) - n) // hop
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hop][:m]
    out = np.zeros((bins, m), np.float32)
    f = np.geomspace(fmin, fmax, bins)
    k = f / SR * n
    for i in range(0, m, 512):
        s = np.abs(np.fft.rfft(fr[i:i + 512] * w, axis=1)) / (n / 4)
        i0 = np.clip(k.astype(int), 0, s.shape[1] - 2)
        fr_ = k - i0
        out[:, i:i + 512] = (s[:, i0] * (1 - fr_) + s[:, i0 + 1] * fr_).T
    return 20 * np.log10(out + 1e-7), f


def sheet(_):
    x, _sr = sf.read(f"{B}/mix.wav", dtype="float32")
    S, f = logspec(x.mean(1))
    im = np.clip((S + 92) / 80, 0, 1)
    im = cv2.applyColorMap((im[::-1] * 255).astype(np.uint8), cv2.COLORMAP_MAGMA)
    rows, per = [], 16
    cols = int(per * BAR * SR / 960)
    for a in range(0, 64, per):
        i = int(T(a) * SR / 960)
        p = im[:, i:i + cols]
        p = cv2.copyMakeBorder(p, 0, 0, 0, max(0, cols - p.shape[1]), cv2.BORDER_CONSTANT)
        p = cv2.resize(p, (1800, 330), interpolation=cv2.INTER_AREA)
        for b in range(per):
            xx = int(b * 1800 / per)
            cv2.line(p, (xx, 0), (xx, 330), (90, 90, 90), 1)
            cv2.putText(p, str(a + b), (xx + 4, 14), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1)
        for fq in (100, 300, 1000, 3000):
            y = int(330 * (1 - np.log(fq / 40) / np.log(12000 / 40)))
            cv2.putText(p, str(fq), (1762, y), cv2.FONT_HERSHEY_SIMPLEX, .4, (200, 255, 200), 1)
        rows.append(p)
    cv2.imwrite(f"{B}/spec.png", np.vstack(rows))
    return ""


def loud(_):
    import pyloudnorm as pyln
    x, _sr = sf.read(f"{B}/mix.wav", dtype="float64")
    m = pyln.Meter(SR, block_size=.4)
    out, line = [], ""
    for b in range(64):
        a = x[int(T(b) * SR):int(T(b + 1) * SR)]
        L = m.integrated_loudness(a) if np.abs(a).max() > 1e-5 else -99
        out.append(L)
        line += f"{b:3d}:{L:6.1f}" + ("\n" if b % 8 == 7 else "  ")
    s = x.mean(1)
    d = (x[:, 0] - x[:, 1]) / 2
    return "每小节响度 LUFS\n" + line + f"左右相关 {np.corrcoef(x[:, 0], x[:, 1])[0, 1]:.2f}  侧/中 {20 * np.log10(d.std() / s.std()):.1f} dB\n"


def balance(_):
    """各段的频段能量，跟"每倍频程掉 4.5 dB"的常见成品曲线比。"""
    x, _sr = sf.read(f"{B}/mix.wav", dtype="float32")
    x = x.mean(1)
    out = "频段相对能量 dB（63 125 250 500 1k 2k 4k 8k）\n"
    for name, a, b in (("纸页", 1, 5), ("树", 7, 11), ("海", 11, 16), ("月", 19, 24), ("窗", 24, 28), ("说错", 30, 35), ("代码", 38, 42), ("声调", 42, 47), ("黎明", 52, 60), ("结尾", 60, 63)):
        s = x[int(T(a) * SR):int(T(b) * SR)]
        P = np.abs(np.fft.rfft(s)) ** 2
        f = np.fft.rfftfreq(len(s), 1 / SR)
        e = [10 * np.log10(P[(f > c / 1.414) & (f < c * 1.414)].sum() + 1e-9) for c in (63, 125, 250, 500, 1000, 2000, 4000, 8000)]
        e = np.array(e) - max(e)
        out += f"  {name:4s} " + " ".join(f"{v:6.1f}" for v in e) + "\n"
    return out


def mask(_):
    """每个字响起来时，说话的弦比其余声音高多少（300-5000 Hz）。"""
    from synth import filt
    v = sf.read(f"{B}/stem_voice.wav", dtype="float32")[0].mean(1) + sf.read(f"{B}/stem_reply.wav", dtype="float32")[0].mean(1)
    o = sum(sf.read(f"{B}/stem_{k}.wav", dtype="float32")[0].mean(1) for k in ("pad", "keys", "bass", "drum", "fx", "amb"))
    v, o = filt(v, "bandpass", (300, 5000)), filt(o, "bandpass", (300, 5000))
    out = "弦比伴奏高（dB），每句取中位数，低于 4 的标 *\n"
    for l in K.LINES:
        q = []
        for s in l["syls"]:
            if s.mute:
                continue
            i, j = int(s.t * SR), int((s.t + min(s.dur, .25)) * SR)
            q.append(20 * np.log10((v[i:j].std() + 1e-9) / (o[i:j].std() + 1e-9)))
        if q:
            md = np.median(q)
            out += f"{l['id']}:{md:.0f}{'*' if md < 4 else ''} "
    return out + "\n"


def pitch(_):
    """从弦的分轨里把音高重新量出来，跟谱子对。旁白、窗里的回复、黎明那几句都量"""
    v = {k: sf.read(f"{B}/stem_{k}.wav", dtype="float32")[0].mean(1) for k in ("voice", "reply")}
    bad, errs = [], []
    n = 4096
    for s in K.SYLS:
        if s.mute or s.dur < .15:
            continue
        for x in (.012 / s.dur, (min(s.dur, .55) - n / SR - .004) / s.dur):
            t = s.t + x * s.dur
            g = min(s.dur, .62 if s.tone == 3 else .46)
            m = s.f0 + (s.f1 - s.f0) * float(K.contour(s.tone, np.array([min(1, (x * s.dur + n / SR / 2) / g)]), g)[0])
            seg = v["reply" if s.who == "win" else "voice"][int(t * SR):int(t * SR) + n]
            if len(seg) < n:
                continue
            f0 = 440 * 2 ** ((m - 69) / 12)
            seg = seg * np.hanning(n)
            S = np.abs(np.fft.rfft(seg, 65536))
            fr = np.arange(len(S)) * SR / 65536
            c = f0 * 2 ** (np.linspace(-6, 6, 241) / 12)
            sc = sum(np.interp(c * h, fr, S) / h ** .3 for h in (1, 2, 3, 4))
            e = np.linspace(-6, 6, 241)[np.argmax(sc)]
            errs.append(abs(e))
            if abs(e) > 1.2:
                bad.append(f"{s.line}/{s.text}{s.tone} {'头' if x < .1 else '尾'} {e:+.1f}")
    return f"音高核对：{len(errs)} 处，偏差中位数 {np.median(errs):.2f} 半音，超过 1.2 半音的 {len(bad)} 处\n  " + "；".join(bad[:24]) + "\n"


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        jobs = [ex.submit(f, 0) for f in (sheet, loud, balance, mask, pitch)]
        for j in jobs:
            print(j.result(), end="")
