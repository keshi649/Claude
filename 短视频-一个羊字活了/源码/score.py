"""原创配乐 + 音效，时间全从 tl.py 取。python score.py 工作目录 → mix.wav（48 kHz 立体声）、music.wav、sfx.wav
120 BPM，B 小调五声（B D E F# A，和 D 大调五声是同一组音，到结尾翻成明亮的 D）。
古筝、二胡、鼓、锣、瓷、水、纸声都是 numpy 合成；扬琴、笛子、唢呐、弦乐、合唱用 FluidSynth + FluidR3 GM。"""
import sys, os, struct, subprocess, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tl
SR = 48000; N = int(SR*tl.DUR); PI2 = 2*np.pi; W = sys.argv[1] if len(sys.argv) > 1 else '.'
SF2 = os.environ.get('SF2', '/usr/share/sounds/sf2/FluidR3_GM.sf2')
rng = np.random.default_rng(2027)
NOTE = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
def mid(n): return NOTE[n[:-1]]+12*(int(n[-1])+1)
def hz(n): return 440*2**((((mid(n) if isinstance(n, str) else n))-69)/12)
def T_(d): return np.arange(int(d*SR))/SR
def noise(d): return rng.normal(size=int(d*SR))
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, min(b, SR*.49)], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def fade(x, a=.002, b=.01):
    x = x.copy(); i, j = max(int(a*SR), 1), max(int(b*SR), 1); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x
class Bus:
    def __init__(s): s.x = np.zeros((N+SR*4, 2))
    def add(s, sig, t, g=1., pan=0.):
        """pan：-1 左 … 1 右"""
        i = int(round(t*SR)); sig = np.asarray(sig)
        if i < 0: sig = sig[-i:]; i = 0
        n = min(len(sig), len(s.x)-i)
        if n <= 0: return
        if sig.ndim == 1: a = (pan+1)*np.pi/4; sig = np.c_[sig*np.cos(a), sig*np.sin(a)]*1.19
        s.x[i:i+n] += g*sig[:n]
def ir(d=1.8, damp=5200, pre=.012, seed=1):
    """合成混响：一片越来越闷的噪声"""
    r = np.random.default_rng(seed); n = int(d*SR); t = np.arange(n)/SR; o = []
    for c in range(2): a = r.normal(size=n)*np.exp(-t*6.9/d); b = lp(a, damp); k = np.clip(t/(d*.6), 0, 1); y = a*(1-k)*.55+b*(.45+k); y = hp(y, 180); o.append(np.r_[np.zeros(int((pre+.003*c)*SR)), y])
    m = min(map(len, o)); o = np.stack([q[:m] for q in o], 1); return o/np.sqrt((o**2).sum(0, keepdims=True))
def verb(x, d=1.8, damp=5200, seed=1): h = ir(d, damp, seed=seed); return np.stack([fftconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], 1)

# ---------- 乐器（合成） ----------
def zheng(f, dur=2.0, vel=1., slide=0., vib=0., beta=.12, tau=.95, bright=1.):
    """古筝/琵琶：一根弦的各次泛音分别衰减；slide：起音从低几个半音滑上来；vib：揉弦"""
    t = T_(dur); b = -slide*np.exp(-t/.035)+vib*np.sin(PI2*5.6*t)*np.clip((t-.12)/.2, 0, 1); ph = PI2*np.cumsum(f*2**(b/12))/SR; o = np.zeros(len(t))
    for k in range(1, 40):
        if k*f > 13000: break
        a = abs(np.sin(k*np.pi*beta))/k**(1.12-.22*bright*vel); tk = tau/(1+.13*(k-1)+(k*f/5200)**1.6); m = min(len(t), int(tk*7*SR)); o[:m] += a*np.exp(-t[:m]/tk)*np.sin(k*np.sqrt(1+3e-5*k*k)*ph[:m]+k)
    pk = bp(noise(.02), 2200, 7000)*np.exp(-T_(.02)/.004); o[:len(pk)] += pk*.55*vel; o = o+.35*bp(o, 260, 620); return fade(o*vel*.42, .0008, .05)
def erhu(seq, vel=1.):
    """二胡：[(起, 长, 音)…]（相对第一个音的秒数），连弓，音与音之间滑过去"""
    t0 = seq[0][0]; end = seq[-1][0]+seq[-1][1]; t = T_(end-t0+.25); p = np.zeros(len(t)); a = np.zeros(len(t))
    for i, (s, d, n) in enumerate(seq): p[int((s-t0)*SR):] = mid(n)
    k = int(.055*SR); w = np.hanning(k); p = np.convolve(np.r_[np.full(k, p[0]), p], w/w.sum())[k//2+k//2:][:len(t)]
    for s, d, n in seq: i, j = int((s-t0)*SR), int((s-t0+d)*SR); u = np.linspace(0, 1, j-i); a[i:j] = np.maximum(a[i:j], np.clip(u/.10, .55, 1)*(.78+.22*np.sin(np.pi*u)))
    a = np.convolve(a, np.hanning(int(.05*SR))/np.hanning(int(.05*SR)).sum(), 'same'); v = .24*np.sin(PI2*5.9*t+.6*np.sin(PI2*.7*t))*np.clip((t % .5)/.18, 0, 1); f = 440*2**((p-69+v)/12); ph = PI2*np.cumsum(f)/SR; o = np.zeros(len(t))
    for h in range(1, 30): fh = h*f; form = .35+1.5*np.exp(-((fh-900)/420)**2)+1.0*np.exp(-((fh-2300)/700)**2)+.35*np.exp(-((fh-3900)/900)**2); o += (fh < 12000)*form/h**.95*np.sin(h*ph+.3*h)
    return fade((o+bp(noise(len(t)/SR)[:len(t)], 1800, 6500)*.10)*a*vel*.16, .03, .10)
def kick(v=1.): t = T_(.42); f = 47+115*np.exp(-t/.028); return np.tanh(1.5*np.sin(PI2*np.cumsum(f)/SR)*np.exp(-t/.13))*.82*v+np.r_[bp(noise(.008), 1500, 7000)*.25, np.zeros(len(t)-int(.008*SR))]*v
def sub808(f, d, v=1., glide=0.):
    t = T_(d+.08); ff = f*2**(glide*np.clip((t-d*.55)/(d*.35), 0, 1)/12); x = np.sin(PI2*np.cumsum(ff)/SR); x = np.tanh(2.6*x*np.exp(-t/(d*1.1)))*.72; y = x*.62+bp(x, 90, 420)*.95; return fade(y*v*.62, .003, .07)
def clap(v=1.):
    o = np.zeros(int(.28*SR))
    for d in (0, .011, .022): i = int(d*SR); n = bp(noise(.26-d), 900, 5200)*np.exp(-T_(.26-d)/(.012 if d < .02 else .075)); o[i:i+len(n)] += n
    return o*.40*v
def hat(v=1., d=.035, f=7200): return hp(noise(d*4), f)*np.exp(-T_(d*4)/d)*.20*v
def taiko(f=78, v=1., d=.9): t = T_(d); x = np.sin(PI2*np.cumsum(f*(1+.55*np.exp(-t/.03)))/SR)*np.exp(-t/.24); y = np.tanh(1.8*x)*.62; q = lp(noise(d), 900)*np.exp(-t/.035)*.85; return fade((y+q)*v, .001, .05)
def bangu(v=1., f=1050): t = T_(.12); return (np.sin(PI2*f*t)*np.exp(-t/.018)+.6*np.sin(PI2*f*1.62*t)*np.exp(-t/.010)+bp(noise(.12), 1500, 5000)*np.exp(-t/.006)*.7)*.42*v
def gong(f, rise, d, v=1., seed=1, dense=26):
    """锣：小锣越敲越高、大锣越敲越低（rise 正负）"""
    r = np.random.default_rng(seed); t = T_(d); ph = PI2*np.cumsum(f*(1+rise*(1-np.exp(-t/.09))))/SR; o = np.zeros(len(t))
    for k in range(dense): q = 1+k*.31+r.uniform(-.07, .07); a = np.exp(-k*.12)*r.uniform(.5, 1); o += a*np.sin(q*ph+r.uniform(0, 6))*np.exp(-t/(d*.33/(1+.10*k)))*(1-np.exp(-t/(.002+.0035*k)))
    return fade(o*.16*v, .001, .1)
def cymbal(d=.5, v=1.): t = T_(d); x = hp(noise(d), 4200)*np.exp(-t/(d*.3)); m = sum(np.sign(np.sin(PI2*f*t)) for f in (3170, 4230, 5410, 6870, 7990))*np.exp(-t/(d*.2)); return fade((x*.30+hp(m, 5000)*.05)*v, .001, .05)
def china(f, v=1., tau=.42): t = T_(1.3); return sum(a*np.sin(PI2*f*q*t+i)*np.exp(-t/(tau*k)) for i, (q, a, k) in enumerate(((1, 1, 1), (2.003, .22, .6), (2.76, .42, .45), (5.40, .20, .22), (8.93, .08, .12))))*.30*v
def bell(v=1., f=2350):
    t = T_(.55); return sum(a*np.sin(PI2*f*q*t)*np.exp(-t/k) for q, a, k in ((1, 1, .16), (1.506, .7, .12), (2.02, .45, .08), (2.74, .35, .05), (3.77, .2, .03)))*.12*v
def tok(f=640, v=1.): t = T_(.14); return (np.sin(PI2*f*t)*np.exp(-t/.022)+.55*np.sin(PI2*f*1.71*t)*np.exp(-t/.012)+.4*np.sin(PI2*f*.5*t)*np.exp(-t/.03)+bp(noise(.14), 900, 4500)*np.exp(-t/.0045)*.6)*.46*v
def riser(d, f0=300, f1=7000, v=1.):
    n = int(d*SR); x = noise(d); o = np.zeros(n); B = 40; e = np.linspace(0, 1, B); u = np.linspace(0, 1, n)     # 一排带通，按时间交叉推上去
    for i in range(10): c = f0*(f1/f0)**(i/9); w = np.exp(-((u*9-i)/.85)**2); o += bp(x, c*.75, c*1.35)*w
    return fade(o*u**1.6*.55*v, .02, .008)
def boom(v=1., f=52, d=1.5): t = T_(d); return fade((np.tanh(1.6*np.sin(PI2*np.cumsum(f*(.72+.9*np.exp(-t/.05)))/SR)*np.exp(-t/.40))*.8+lp(noise(d), 420)*np.exp(-t/.16)*.9)*v, .001, .2)
def whoosh(d=.45, c=1200, v=1., up=True): t = T_(d); u = t/d; x = noise(d); a, b = bp(x, c*.35, c*.9), bp(x, c*.9, c*3.2); k = u if up else 1-u; return fade((a*(1-k)+b*k)*np.sin(np.pi*u**1.4)**2*.55*v, .01, .03)
def bubbles(d, n, v=1., f=(420, 1500)):
    o = np.zeros(int((d+.12)*SR))
    for _ in range(n): t = T_(rng.uniform(.02, .07)); f0 = rng.uniform(*f); i = int(rng.uniform(0, d)*SR); x = np.sin(PI2*np.cumsum(f0*(1+1.1*t/t[-1]))/SR)*np.clip(np.sin(np.pi*t/t[-1]), 0, 1)**.7*np.exp(-t/.03); o[i:i+len(x)] += x*rng.uniform(.2, 1)
    return o*.16*v
def splash(v=1.): t = T_(.5); x = bp(noise(.5), 900, 7500)*np.exp(-t/.075)*(1-np.exp(-t/.004)); o = x*.34; b = bubbles(.35, 16, .8, (500, 1900)); m = min(len(o), len(b)); o[:m] += b[:m]; return o*v
def paper(v=1., f=2300): t = T_(.09); return (bp(noise(.09), f*.55, f*2)*np.exp(-t/.011)*.5+np.sin(PI2*170*t)*np.exp(-t/.018)*.5)*.55*v
def tear(d=.4, v=1.):
    n = int(d*SR); e = np.repeat(rng.gamma(.7, 1., n//70+1), 70)[:n]; e = lp(e, 900); u = np.linspace(0, 1, n); return fade(bp(noise(d), 1300, 9000)*np.clip(e, 0, 4)*np.sin(np.pi*u**.55)*.26*v, .002, .03)
def snip(v=1.): t = T_(.16); a = bp(noise(.16), 3200, 9500)*(np.exp(-t/.010)+.9*np.exp(-np.clip(t-.055, 0, 9)/.012)*(t > .055)); return (a*.30+np.sin(PI2*3900*t)*np.exp(-np.clip(t-.055, 0, 9)/.03)*(t > .055)*.06)*v
def zipp(d=.14, v=1.): return whoosh(d, 3300, v*.8)
def firework(v=1., far=.5):
    d = 1.7; t = T_(d); b = boom(.9, 64, d)*.8+lp(noise(d), 2600)*np.exp(-t/.10)*.55; c = np.zeros(len(t))
    for _ in range(90): i = int((.22+rng.gamma(1.8, .20))*SR); x = hp(noise(.012), 2500)*np.exp(-T_(.012)/.0022)*rng.uniform(.2, 1); m = min(len(x), max(len(c)-i, 0)); c[i:i+m] += x[:m]
    return fade(lp(b+c*.42*(1-far*.5), 9000-6000*far)*v, .001, .1)

# ---------- FluidSynth ----------
def midi(path, prog, ev, ctl=()):
    """ev：(秒, 长, 音名或音高, 力度)；ctl：(秒, 控制器, 值)"""
    E = [(0, 2, bytes([0xC0, prog]))]; q = lambda t: int(round(t/.5*960))
    for t, d, n, v in ev: k = n if not isinstance(n, str) else mid(n); E += [(q(t), 1, bytes([0x90, k, int(np.clip(v, 1, 127))])), (q(t+d), 0, bytes([0x80, k, 0]))]
    for t, c, v in ctl: E.append((q(t), 0, bytes([0xB0, c, int(v)])))
    E.sort(key=lambda e: (e[0], e[1])); b = b''; last = 0
    def vl(n):
        o = [n & 127]; n >>= 7
        while n: o.append((n & 127) | 128); n >>= 7
        return bytes(o[::-1])
    for t, _, m in E: b += vl(t-last)+m; last = t
    b += vl(960)+b'\xff\x2f\x00'; open(path, 'wb').write(b'MThd'+struct.pack('>IHHH', 6, 0, 1, 960)+b'MTrk'+struct.pack('>I', len(b)+7)+b'\x00\xff\x51\x03'+(500000).to_bytes(3, 'big')+b)
def fluid(name, prog, ev, ctl=()):
    d = W+'/stems'; os.makedirs(d, exist_ok=True); m, w = f'{d}/{name}.mid', f'{d}/{name}.wav'; midi(m, prog, ev, ctl)
    subprocess.run(['fluidsynth', '-ni', '-q', '-g', '.7', '-R', '0', '-C', '0', '-r', str(SR), '-F', w, SF2, m], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with wave.open(w) as f: x = np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, 2)/32768.
    y = np.zeros((N+SR*4, 2)); k = min(len(x), len(y)); y[:k] = x[:k]; return y

# ==================== 谱子 ====================
B = tl.BEAT; S16 = B/4
def seq(t0, s): return [(t0+a*S16, d*S16, n, v) for a, d, n, v in s]
THEME1 = [(0, 2, 'B4', 100), (2, 1, 'B4', 74), (3, 1, 'D5', 86), (4, 2, 'E5', 104), (6, 2, 'F#5', 96), (8, 2, 'E5', 100), (10, 1, 'D5', 82), (11, 1, 'E5', 88), (12, 2, 'B4', 98), (14, 1, 'A4', 78), (15, 1, 'B4', 84)]
THEME2 = [(0, 2, 'D5', 100), (2, 1, 'D5', 74), (3, 1, 'E5', 86), (4, 2, 'F#5', 104), (6, 2, 'A5', 100), (8, 2, 'F#5', 100), (10, 1, 'E5', 84), (11, 1, 'D5', 84), (12, 2, 'E5', 100), (14, 1, 'F#5', 90), (15, 1, 'A5', 96)]
THEME3 = [(0, 3, 'D6', 112), (3, 1, 'E6', 96), (4, 4, 'F#6', 116), (8, 2, 'E6', 108), (10, 1, 'D6', 94), (11, 1, 'E6', 98), (12, 2, 'B5', 104), (14, 1, 'A5', 92), (15, 1, 'B5', 98)]
CH = {4: ('B', 'F#', 'B', 'D'), }
def score():
    mus, drm, low, pad, wet = Bus(), Bus(), Bus(), Bus(), Bus()            # 旋律、鼓、低音、铺底、送混响
    def pl(t, n, v=1., pan=0., w=.35, **k): x = zheng(hz(n), vel=v, **k); mus.add(x, t, .62, pan); wet.add(x, t, .62*w, pan*.6)
    def gliss(t, d, a, b, v=.7, up=True):
        P = [n for n in range(mid(a), mid(b)+1) if n % 12 in (11, 2, 4, 6, 9)]; P = P if up else P[::-1]
        for i, n in enumerate(P): u = i/(len(P)-1); pl(t+d*u**.85, n, v*(.35+.65*u), -.5+u if up else .5-u, .5, dur=1.5, tau=.8)
    # —— 0~2 秒：纸上，几乎没有声音，等那颗珠子 ——
    pl(.0, 'B2', .85, -.1, .8, dur=3.2, tau=1.9, slide=.0, vib=.12, bright=.4); pl(.5, 'B1', 1., 0, .9, dur=3.2, tau=1.6, bright=.5); pl(.5, 'F#2', .7, .1, .8, dur=3, tau=1.6, bright=.5)
    gliss(.62, .66, 'B3', 'B5', .62); pl(1.33, 'B5', .85, .15, .9, dur=1.6); pl(1.42, 'F#6', .6, .2, .9, dur=1.4)
    # —— 2~4 秒：跑起来 ——
    for i, (a, n) in enumerate(((0, 'B3'), (2, 'F#4'), (4, 'B4'), (6, 'D5'), (7, 'E5'), (8, 'F#5'), (10, 'E5'), (11, 'D5'), (12, 'E5'), (13, 'F#5'), (14, 'A5'), (15, 'B5'))): pl(2.+a*S16, n, .62+.028*i, (-1)**i*.25, .35, dur=1.3, slide=1.2 if a in (4, 8) else 0)
    for t, v in ((2., .55), (2.5, .5), (3., .62), (3.5, .85), (3.625, .4), (3.75, .55), (3.875, .7)): drm.add(taiko(74 if t != 3.5 else 62, v), t, .75); wet.add(taiko(74, v), t, .22)
    drm.add(riser(1.5, 260, 6500, .55), 2.48, .6)
    # —— 主题：活字（琵琶）→ 青花（笛子 + 瓷）→ 丝绣（二胡）→ 螺钿（八音盒）→ 剪纸（锣鼓）→ 花灯（全体） ——
    for t0, th in ((4., THEME1), (6., THEME2)):
        for t, d, n, v in seq(t0, th): pl(t, n, v/112, .12, .30, dur=1.2, tau=.55, beta=.09, slide=1.0 if d >= 2 and v > 98 else 0); pl(t, mid(n)-12, v/170, -.25, .2, dur=1., tau=.6)
    for i, t in enumerate((7.5, 7.5+S16/2, 7.5+S16, 7.5+1.5*S16, 7.5+2*S16, 7.5+2.5*S16, 7.5+3*S16, 7.5+3.5*S16)): pl(t, 'A5', .5+.05*i, .2, .4, dur=.7, tau=.4)      # 轮指
    for i, t in enumerate(tl.HOP): n = ('B4', 'D5', 'E5', 'F#5', 'A5', 'B5', 'D6')[i]; x = china(hz(n), 1.); mus.add(x, t, .60, -.35+.1*i); wet.add(x, t, .5, -.35+.1*i); y = china(hz(n)*2, .5, .3); mus.add(y, t+S16*2, .34, .3); wet.add(y, t+S16*2, .4, .3)
    e_ = erhu([(12.0, .48, 'D5'), (12.5, .48, 'E5'), (13.0, .73, 'F#5'), (13.75, .24, 'A5'), (14.0, .73, 'F#5'), (14.75, .24, 'E5'), (15.0, .48, 'D5'), (15.5, .24, 'E5'), (15.75, .30, 'F#5')], 1.); mus.add(e_, 12., .80, -.08); wet.add(e_, 12., .50, 0)
    for k in range(32): n = (('G3', 'B3', 'D4', 'F#4', 'B4', 'F#4', 'D4', 'B3'), ('D3', 'A3', 'D4', 'F#4', 'A4', 'F#4', 'E4', 'A3'))[k//16][k % 8]; pl(12+k*S16, n, .34+.10*(k % 4 == 0), .35 if k % 2 else -.35, .4, dur=1.1, tau=.7, bright=.6)
    for k in range(16): n = ('E5', 'B5', 'D6', 'E6', 'F#6', 'E6', 'D6', 'B5')[k % 8]; x = china(hz(n), .5, .55); mus.add(x, 16+k*S16, .38*(1.15 if k % 4 == 0 else .8), .5*np.sin(k*1.3)); wet.add(x, 16+k*S16, .50, .5*np.sin(k*1.3))
    gliss(17.5, .46, 'E4', 'E6', .5)
    for k in range(16): n = ('B4', 'B4', 'D5', 'E5', 'F#5', 'E5', 'D5', 'E5', 'F#5', 'F#5', 'A5', 'B5', 'A5', 'B5', 'D6', 'E6')[k]; pl(18+k*S16, n, .55+.022*k, .15*(-1)**k, .25, dur=.9, tau=.45, beta=.09)
    # —— 撞破灯笼：先静一下，腾空那一秒只有弦乐往上托 ——
    pl(20., 'B2', .8, 0, .8, dur=2, tau=1.3, bright=.5); pl(20.25, 'F#3', .45, .1, .6, dur=1.6); pl(20.5, 'B3', .5, -.1, .6, dur=1.6); gliss(20.78, .62, 'E4', 'B6', .55); pl(tl.CATCH, 'F#6', .9, .1, 1., dur=1.4); pl(tl.CATCH+.06, 'B6', .8, -.1, 1., dur=1.4)
    for t, d, n, v in seq(22., THEME3):
        for r in range(max(1, int(d*2)-1)): pl(t+r*S16/2, n, v/125*(1 if r == 0 else .55), .1, .3, dur=.9, tau=.5, beta=.09)
    # —— 24 秒以后：亮堂堂的 D，慢慢散掉；25 秒盖章 ——
    for i, n in enumerate(('D3', 'A3', 'D4', 'F#4', 'A4', 'D5')): pl(24.+i*.028, n, .85-.05*i, -.4+.16*i, .8, dur=2.6, tau=1.5)
    for t, n, v in ((24.5, 'A5', .5), (24.75, 'F#5', .45), (25.0, 'D3', .8), (25.0, 'D5', .6), (25.5, 'A5', .35)): pl(t, n, v, 0, .9, dur=2.2, tau=1.4, vib=.1)
    # —— 扬琴、笛子、唢呐、弦乐、合唱、拨弦 ——
    Q = {}
    Q['扬琴'] = (15, [e for t0, c in ((4, 'B3 F#4 B4 F#4'), (5, 'B3 F#4 D5 F#4'), (6, 'G3 D4 B4 D4'), (7, 'A3 E4 A4 E4'), (8, 'D4 A4 D5 A4'), (9, 'D4 F#4 A4 F#4'), (10, 'A3 E4 A4 E4'), (11, 'B3 F#4 B4 F#4'), (22, 'G4 D5 B5 D5'), (22.5, 'G4 D5 G5 D5'), (23, 'A4 E5 A5 E5'), (23.5, 'A4 E5 B5 E5')) for i, n in enumerate(c.split()) for e in [(t0+i*(.25 if t0 < 22 else .125), .22, n, 74+16*(i == 0))]])
    dz = [(8., .72, 'A5', 92), (8.75, .24, 'B5', 86), (9., .48, 'A5', 94), (9.5, .48, 'F#5', 88), (10., .72, 'E5', 92), (10.75, .24, 'F#5', 84), (11., .48, 'D5', 90), (11.5, .24, 'E5', 86), (11.75, .22, 'F#5', 92)]; dz += [(t, d*.95, mid(n), v) for t, d, n, v in seq(22., THEME3)]+[(24., 1.1, 'D6', 88)]
    gr = [(t-.055, .05, mid(n)+(3 if mid(n) % 12 in (11, 6) else 2), 70) for t, d, n, v in dz if d > .4 and not isinstance(n, int)]; Q['笛'] = (73, dz+gr); Q['箫'] = (77, [(t, d, (mid(n) if isinstance(n, str) else n), int(v*.62)) for t, d, n, v in dz])
    Q['唢呐'] = (111, [(t, d*.92, mid(n)-12, int(v*.80)) for t, d, n, v in seq(22., THEME3)])
    CHD = [(4, 2, 'B2 F#3 B3 D4'), (6, 1, 'G2 D3 B3 D4'), (7, 1, 'A2 E3 A3 E4'), (8, 2, 'D3 A3 D4 F#4'), (10, 1, 'A2 E3 A3 E4'), (11, 1, 'B2 F#3 B3 D4'), (12, 2, 'G2 D3 B3 F#4'), (14, 1, 'D3 A3 D4 F#4'), (15, 1, 'A2 E3 A3 E4'), (16, 2, 'E2 B2 D3 B3'), (18, 1, 'B2 F#3 B3 D4'), (19, 1, 'A2 E3 A3 E4'), (20.75, .6, 'B3 F#4'), (21.35, .62, 'D4 A4 D5'), (22, 1, 'G2 D3 B3 D4 G4 B4'), (23, 1, 'A2 E3 A3 E4 A4 C#5'), (24, 1.7, 'D3 A3 D4 F#4 A4 D5')]
    Q['弦乐'] = (48, [(t, d*.99, n, 62 if t < 12 else 84 if t < 16 else 60 if t < 20 else 92) for t, d, c in CHD if t >= 8 or t == 6 for n in c.split()], [(20.6, 11, 40), (20.9, 11, 70), (21.2, 11, 95), (21.5, 11, 115), (21.8, 11, 127), (24.3, 11, 110), (24.8, 11, 80), (25.2, 11, 50)])
    Q['合唱'] = (52, [(t, d*.99, n, 88) for t, d, c in CHD if t in (16, 20.75, 21.35, 22, 23, 24) for n in c.split()[-3:]], [(20.6, 11, 30), (21, 11, 70), (21.5, 11, 110), (21.9, 11, 127), (24.4, 11, 95), (25, 11, 50)])
    Q['拨弦'] = (45, [(t0+a*S16, .15, n, 80) for t0, n in ((4, 'B2'), (5, 'B2'), (6, 'G2'), (7, 'A2'), (8, 'D3'), (9, 'D3'), (10, 'A2'), (11, 'B2')) for a in (0, 3, 6)])
    with ThreadPoolExecutor(4) as ex: R = dict(zip(Q, ex.map(lambda k: fluid(k, *Q[k]), Q)))
    for k, g, w in (('扬琴', .50, .30), ('笛', .62, .55), ('箫', .30, .5), ('唢呐', .26, .30), ('拨弦', .70, .15)): mus.x += R[k]*g; wet.x += R[k]*g*w
    pad.x += R['弦乐']*.62+R['合唱']*.62; wet.x += R['弦乐']*.28+R['合唱']*.40
    # —— 鼓、低音 ——
    K = [4, 4.75, 5.25, 6, 6.75, 7.25, 8, 8.75, 9.25, 10, 10.75, 11.25, 12, 12.75, 14, 14.75, 16, 18, 18.5, 19, 19.25, 19.5, 19.75, 22, 22.375, 22.75, 23, 23.375, 23.625]
    for t in K: drm.add(kick(.95 if t < 12 or t >= 22 else .8), t, .86)
    for t in (4.5+np.arange(8)*1.).tolist()+[13., 15., 22.5, 23.5]: drm.add(clap(.9), t, .9); wet.add(clap(.9), t, .25); drm.add(bangu(.8, 880), t, .5, .2)
    for t0 in np.arange(4, 12, .5).tolist()+[22., 22.5, 23., 23.5]:
        for k in range(4): drm.add(hat((.9, .45, .7, .5)[k]*rng.uniform(.85, 1.1)), t0+k*S16, .85, .25)
    for t0, n, d in ((5.75, 6, .25), (7.5, 8, .5), (9.75, 6, .25), (11.5, 12, .5), (15.5, 8, .5), (22.75, 6, .25), (23.75, 6, .25)):      # 踩镲连滚
        for k in range(n): drm.add(hat(.35+.55*k/n, .025), t0+d*k/n, .85, -.3+.6*k/n)
    for t0 in np.arange(12, 16, 1.).tolist(): drm.add(hat(.6, .16, 6000), t0+.5, .5, -.2); [drm.add(hat(.5), t0+q, .6, .3) for q in (0, .25, .75)]
    for t in (16.5, 17., 17.25, 17.75): drm.add(bangu(.55, 1250), t, .55, .3); wet.add(bangu(.55, 1250), t, .4)
    # 锣鼓点（剪纸）：仓 — 才 台 才 | 仓 才台 才台 仓
    for t, w in ((18., '仓'), (18.25, '才'), (18.5, '台'), (18.75, '才'), (19., '仓'), (19.25, '才'), (19.375, '台'), (19.5, '才'), (19.625, '台'), (19.75, '仓')):
        if w == '仓': x = gong(196, -.05, 1.5, 1., 3, 30); drm.add(x, t, .62); wet.add(x, t, .25); drm.add(cymbal(.45, .9), t, .7); drm.add(taiko(70, 1.), t, .7)
        if w == '才': drm.add(cymbal(.22, .9), t, .62, .3); drm.add(bangu(.8), t, .5)
        if w == '台': x = gong(760, .075, .8, 1., 5, 14); drm.add(x, t, .62, -.3); wet.add(x, t, .2)
    for k in range(16): drm.add(bangu(.25+.6*k/16, 980+12*k), 19+k*S16, .40, -.1)
    # 撞破、落地、收尾
    drm.add(riser(.62, 300, 6000, .8), 20.12, .6); drm.add(boom(1., 50, 1.6), tl.BREAK, .85); drm.add(cymbal(1.6, 1.), tl.BREAK, .55); wet.add(cymbal(1.2, .8), tl.BREAK, .3); drm.add(riser(.98, 500, 9000, .8), 21., .60)
    for q in (21., 21.25, 21.5, 21.625, 21.75, 21.8125, 21.875, 21.9375): drm.add(taiko(66+(q-21)*16, .35+.55*(q-21)), q, .55)
    x = gong(150, -.06, 3.2, 1.2, 9, 34); drm.add(x, 22., .75); wet.add(x, 22., .35); drm.add(boom(1., 49, 1.8), 22., .7); drm.add(cymbal(2.2, 1.1), 22., .7); [drm.add(taiko(f, .8), t, .6) for t, f in ((22.25, 82), (22.625, 74), (23.25, 82), (23.5, 90), (23.625, 82), (23.75, 74), (23.875, 66))]
    x = gong(147, -.05, 3., 1., 11, 30); drm.add(x, 24., .5); wet.add(x, 24., .4); drm.add(boom(.9, 55, 1.6), 24., .55); drm.add(cymbal(1.8, .8), 24., .45)
    for t, d, n, g in ((4, .70, 'B1', 0), (4.75, .45, 'B1', 0), (5.25, .70, 'B1', 3), (6, .70, 'G1', 0), (6.75, .24, 'G1', 0), (7, .45, 'A1', 0), (7.5, .46, 'A1', 2), (8, .70, 'D2', 0), (8.75, .45, 'D2', 0), (9.25, .70, 'D2', -2), (10, .70, 'A1', 0), (10.75, .24, 'A1', 0), (11, .45, 'B1', 0), (11.5, .46, 'B1', 3), (12, 1.6, 'G1', 0), (14, .95, 'D2', 0), (15, .95, 'A1', 0), (16, 1.9, 'E2', 0), (18, .9, 'B1', 0), (19, .9, 'A1', 0), (22, .36, 'G1', 0), (22.375, .36, 'G1', 0), (22.75, .24, 'G1', 2), (23, .36, 'A1', 0), (23.375, .24, 'A1', 0), (23.625, .36, 'A1', 5), (24, 1.7, 'D2', 0)): low.add(sub808(hz(n), d, .9 if t not in (12, 16) else .6, g), t, .66)
    # 底鼓一响，铺底和低音让一下
    dk = np.ones(len(pad.x))
    for t in K: i = int(t*SR); u = np.arange(int(.20*SR))/(.20*SR); dk[i:i+len(u)] = np.minimum(dk[i:i+len(u)], .42+.58*u**.8)
    pad.x *= dk[:, None]; low.x *= (.35+.65*dk)[:, None]; R_ = verb(wet.x, 2.1, 5600)
    gap = np.ones(len(pad.x)); i, j = int((tl.BREAK-.07)*SR), int(tl.BREAK*SR); gap[i:j] = np.linspace(1, .12, j-i); i2, j2 = int(21.955*SR), int(22*SR); gap[i2:j2] = np.linspace(1, .10, j2-i2)      # 撞破、落地前各留一小口气
    body = mus.x*.92+pad.x*.62+R_*.52; return (body*gap[:, None]+drm.x*.86+low.x*.78)

# ==================== 音效 ====================
HIND = .21                                             # 后蹄比前蹄晚多少
def effects():
    d, w = Bus(), Bus(); P = lambda x, t, g=1., pan=0., r=.2: (d.add(x, t, g, pan), w.add(x, t, g*r, pan))
    # 屋里很安静，窗外几声鸟
    P(lp(hp(noise(4.), 200), 900)*.010, 0., 1., 0, 0)
    for t0, f in ((.10, 3300), (.24, 3900), (24.95, 3500), (25.12, 4100), (25.45, 3700)): t = T_(.09); P(np.sin(PI2*np.cumsum(f*(1+.16*np.sin(PI2*11*t)))/SR)*np.sin(np.pi*t/.09)**2*.05, t0, 1., .5, 1.2)
    # 珠子滚过来 → 撞上去 → 墨散开、流
    t = T_(.52); roll = bp(noise(.52), 260, 1500)*(.6+.4*np.sin(PI2*np.cumsum(20+22*t)/SR))*(t/.52)**1.3; P(fade(roll*.32, .02, .004), 0., 1., -.35, .1)
    P(tok(1500, .7), .5, .8, -.2); P(boom(1., 60, 1.2), .5, .62, 0, .3); P(splash(1.2), .505, .95, -.1, .4); P(whoosh(.85, 520, 1.5), .5, .8, .1, .4); P(bubbles(.75, 46, 1.), .56, .75, .05, .4)
    P(bell(1.1), 1.34, .8, .05, .7); P(bell(.8, 2900), 1.42, .7, .1, .7)
    for k in range(7): P(bp(noise(.05), 500, 2600)*np.sin(np.pi*T_(.05)/.05)**2*.34, 1.17+k*.068, .8, (-1)**k*.2, .1); P(bell(.42, 2200+60*k), 1.18+k*.068, .8, (-1)**k*.2, .3)
    # 每一步的蹄声：踩什么是什么声；铃铛跟着响
    for i, t0 in enumerate(tl.LANDS):
        if t0 < 2. or t0 > 22.3: continue
        for h, dt in enumerate((0, .035, HIND, HIND+.04)):
            t1 = t0+dt; v = (1., .55, .7, .45)[h]*(1.25 if t0 in (3.5, 8.5, 12.5, 16.5, 18.5, 22.) else 1); pan = .12*(-1)**h
            if 8.2 < t0 < 11.8 and h > 1: continue                                     # 青花那段是四脚齐跳
            if t1 < 3.4: P(paper(.75*v, 1700), t1, .75, pan, .1)
            elif t1 < 8: P(tok(rng.uniform(520, 820), .85*v), t1, .80, pan, .22)
            elif t1 < 12: P(china(rng.uniform(1500, 1900), .55*v, .12), t1, .6, pan, .3); (P(splash(.95*v), t1+.01, .70, pan, .3) if h == 0 else None)
            elif t1 < 16: P(lp(paper(1.1*v, 900), 1400), t1, .95, pan, .1)
            elif t1 < 18: P(china(rng.uniform(1900, 2700), .42*v, .07), t1, .60, pan, .5); P(tok(1250, .3*v), t1, .5, pan, .2)
            elif t1 < tl.BREAK: P(paper(.85*v, 2900), t1, .85, pan, .1)
            else: P(china(rng.uniform(900, 1200), .5*v, .2), t1, .6, pan, .5)
        P(bell(.62, 2350+rng.uniform(-80, 80)), t0+.03, .62, .08, .35); P(bell(.38, 2500), t0+.27, .6, -.08, .35)
    # 红珠蹦跳：总落在两拍中间
    for k in range(5, 41):
        t0 = .25+.5*k
        if 3.6 < t0 < 8: P(tok(1050, .45), t0, .6, .35, .2)
        elif 8 < t0 < 12: P(china(2300, .30, .16), t0, .55, .35, .4)
        elif 16 < t0 < 18: P(china(3000, .25, .10), t0, .5, .35, .6)
        elif 18 < t0 < 20.4: P(paper(.4, 3300), t0, .7, .35, .1)
    # 大跳的风声
    for t0, c in ((3.55, 900), (7.6, 1000), (11.6, 900), (15.6, 1000), (17.6, 1100)): P(whoosh(.62, c, 1.), t0, .62, -.1, .2)
    # 活字：一片片顶起来，噼里啪啦
    for t1 in np.sort(np.r_[rng.uniform(3.5, 4.3, 26), rng.uniform(4.3, 7.9, 70)]): P(tok(rng.uniform(380, 1300), rng.uniform(.10, .30)), t1, .55, rng.uniform(-.8, .8), .25)
    # 青花：跳进碗里
    P(splash(1.5), 8.5, .55, 0, .4); P(bubbles(3.3, 60, .8, (600, 2100)), 8.5, .45, 0, .4)
    # 丝绣：过绣绷、针线飞
    P(whoosh(.5, 700, 1.3, False), 11.85, .6, 0, .3); P(lp(paper(1.4, 700), 1100), 12.02, .9)
    for t1 in np.sort(rng.uniform(12.3, 15.7, 26)): P(zipp(rng.uniform(.09, .18), rng.uniform(.25, .5)), t1, .45, rng.uniform(-.7, .7), .2)
    # 螺钿：贝壳片飞起来，一片碎闪
    for t1 in np.sort(np.r_[rng.uniform(15.9, 16.7, 26), rng.uniform(16.7, 17.9, 34)]): P(china(rng.uniform(2600, 5200), rng.uniform(.06, .20), .12), t1, .55, rng.uniform(-.9, .9), .9)
    # 剪纸：穿过月洞窗、剪刀、纸层立起来；红珠先捅个窟窿，小羊再撞破
    P(whoosh(.42, 1500, 1.2, False), 17.88, .6, 0, .2); [P(snip(.9), q, .7, p, .2) for q, p in ((18.12, -.4), (18.37, .3), (18.62, -.2), (18.87, .4))]
    for t1 in rng.uniform(18.05, 19.4, 16): P(paper(rng.uniform(.3, .6), rng.uniform(1500, 3600)), t1, .6, rng.uniform(-.7, .7), .15)
    P(paper(1.5, 1200), 20.56, 1., .3, .2); P(tear(.22, .9), 20.58, .8, .3, .2); P(tear(.55, 1.6), tl.BREAK-.015, .72, 0, .3); P(paper(1.8, 900), tl.BREAK, .9); P(whoosh(.9, 800, 1.2), tl.BREAK, .5, -.1, .4)
    for t1 in 20.8+rng.gamma(2., .16, 22): P(paper(rng.uniform(.15, .4), rng.uniform(1800, 4200)), t1, .6, rng.uniform(-.8, .2), .3)
    # 吞下珠子：叮、咕噜；落地灯亮；烟花
    P(bell(1.3, 2750), tl.CATCH, .9, 0, .9); P(china(hz('F#6'), .8, .6), tl.CATCH, .6, 0, 1.); t = T_(.16); P(fade(np.sin(PI2*np.cumsum(420-1500*t+3200*t*t)/SR)*np.sin(np.pi*t/.16)*.40, .004, .02), tl.CATCH+.10, .8, 0, .3)
    P(whoosh(.55, 500, 1.6), tl.LIT-.07, .8, 0, .5)
    for i, t0 in enumerate(tl.FIRE): P(firework((1.1, .8, .85, .8, .75, .7, .6)[i], (.15, .4, .35, .45, .45, .55, .6)[i]), t0, .62, (.25, -.5, .55, -.1, .4, -.6, .1)[i], .5)
    for t0, p in ((21.55, .3), (21.85, -.4), (22.2, .5)): t = T_(.42); P(fade(np.sin(PI2*np.cumsum(1500+1700*(t/.42)**.6+25*np.sin(PI2*31*t))/SR)*.030, .05, .06), t0, 1., p, .8)
    P(bubbles(1.6, 34, .7, (380, 1000)), 22.6, .40, 0, .5); P(lp(hp(noise(2.), 250), 1500)*np.sin(np.pi*T_(2.)/2.)**2*.03, 22.6, 1., 0, .3)
    # 回到纸上：盖章
    P(whoosh(.7, 420, 1.1, False), 24.25, .6, 0, .5); P(whoosh(.26, 700, .7), 24.76, .6, .3, .1); P(taiko(92, 1.1, .5), 25., .75, .25, .35); P(tok(300, 1.2), 25., .8, .25, .2); P(paper(1.3, 1100), 25.004, .8, .25, .2); P(paper(.7, 2600), 25.17, .6, .3, .1); P(bell(.7), 25.5, .7, 0, .9); P(bell(.4, 2900), 25.62, .6, 0, .9)
    return d.x+verb(w.x, 1.5, 6800, seed=5)*.55

# ==================== 混音 ====================
def lufs(x):
    a = np.stack([x[:, c] for c in (0, 1)], 1); k1 = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1., -1.69065929318241, .73248077421585]]); k2 = np.array([[1., -2., 1., 1., -1.99004745483398, .99007225036621]]); y = sosfilt(k2, sosfilt(k1, a, axis=0), axis=0)
    n, h = int(.4*SR), int(.1*SR); P = np.array([(y[i:i+n]**2).mean(0).sum() for i in range(0, len(y)-n+1, h)]); L = -.691+10*np.log10(P+1e-12); g = P[L > -70]; r = -.691+10*np.log10(g.mean())-10; g = P[(L > -70) & (L > r)]; return -.691+10*np.log10(g.mean())
def limit(x, ceil=.80, look=.004, rel=.09):
    """前瞻限幅：按 4 倍过采样的峰值算增益"""
    up = np.abs(resample_poly(x, 4, 1, axis=0)).max(1); pk = up[:len(x)*4].reshape(-1, 4).max(1); g = np.minimum(1., ceil/np.maximum(pk, 1e-9)); n = int(look*SR); from scipy.ndimage import minimum_filter1d; g = minimum_filter1d(g, 2*n+1); a = np.exp(-1/(rel*SR)); o = np.empty(len(g)); y = 1.
    for i in range(0, len(g), 16): m = g[i:i+16].min(); y = m if m < y else 1-(1-y)*a**16 if (1-(1-y)*a**16) < m else m; o[i:i+16] = y
    w = np.hanning(2*n+1); return x*np.convolve(o, w/w.sum(), 'same')[:, None]
def comp(x, th=-20., ratio=2., att=.012, rel=.16):
    """轻轻压一下，让整首粘在一起"""
    e = sosfilt(butter(1, 1/(PI2*att), 'low', fs=SR, output='sos'), (x**2).mean(1)); e = np.maximum(e, 1e-9); s = sosfiltfilt(butter(1, 1/(PI2*rel), 'low', fs=SR, output='sos'), 10*np.log10(e)); return x*10**(-np.clip(s-th, 0, None)*(1-1/ratio)/20)[:, None]
def save(p, x):
    with wave.open(p, 'wb') as f: f.setnchannels(2); f.setsampwidth(3); f.setframerate(SR); q = np.clip(np.round(x*8388607), -8388608, 8388607).astype('<i4'); f.writeframes(np.ascontiguousarray(q).reshape(-1).view('u1').reshape(-1, 4)[:, :3].tobytes())
if __name__ == '__main__':
    with ThreadPoolExecutor(2) as ex: a, b = ex.submit(score), ex.submit(effects); m, s = a.result()[:N], b.result()[:N]
    m = comp(m*.8); m = m+.22*sosfilt(butter(1, 5200, 'high', fs=SR, output='sos'), m, axis=0); m = m*10**((-16.4-lufs(m))/20); s = comp(s*10**((-22-lufs(s))/20), -27., 2.6); s = s*10**((-19.6-lufs(s))/20)      # 音效压平一点：小声的蹄声、铃声听得见，撕纸、烟花不至于盖过音乐
    e = np.ones(N); k = int(.35*SR); e[-k:] = np.cos(np.linspace(0, np.pi/2, k))**.8; x = (m+s)*e[:, None]; x = hp(x.T, 28).T if False else sosfilt(butter(2, 28, 'high', fs=SR, output='sos'), x, axis=0)
    for _ in range(3): x = limit(x*10**((-16.0-lufs(x))/20))
    save(W+'/mix.wav', x); save(W+'/music.wav', m); save(W+'/sfx.wav', s); f = np.abs(np.fft.rfft(x.mean(1)))**2; q = np.fft.rfftfreq(N, 1/SR); E = lambda a, b: 100*f[(q >= a) & (q < b)].sum()/f.sum()
    print('响度 %.1f LUFS  峰值 %.2f dBTP  <60 %.0f%%  60-250 %.0f%%  250-2k %.0f%%  2k+ %.0f%%' % (lufs(x), 20*np.log10(np.abs(resample_poly(x, 4, 1, axis=0)).max()), E(0, 60), E(60, 250), E(250, 2000), E(2000, 24000)))
    for t0 in range(0, 26, 2): print('%2d-%2d 秒 %.1f LUFS（音乐 %.1f 音效 %.1f）' % (t0, t0+2, *(lufs(q[t0*SR:(t0+2)*SR]) for q in (x, m, s))))
