"""小羊的动作：一步 = 一拍。前蹄落地踩在拍子上；想跳得远，就把腾空那一段拉长。
Run(步子表, x(t), 地面高度) 预先算好整段动作（含耳朵、尾巴、铃铛的弹簧），state(t) 取某一刻的骨头矩阵。"""
import numpy as np
from lamb import BONES, PARENT, JOINT

def R(ax, a):
    c, s = np.cos(a), np.sin(a); M = np.eye(4)
    if ax == 'p': M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, -s, s, c      # 俯仰：正 = 抬头
    if ax == 'y': M[0, 0], M[0, 1], M[1, 0], M[1, 1] = c, -s, s, c      # 偏航：正 = 往 +Y（远离镜头）
    if ax == 'r': M[1, 1], M[1, 2], M[2, 1], M[2, 2] = c, -s, s, c      # 侧滚
    return M
def Tr(v): M = np.eye(4); M[:3, 3] = v; return M
def about(j, M): return Tr(j) @ M @ Tr(-j)
def apply(M, p): return M[:3, :3] @ p + M[:3, 3]
sm = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))
def ease(x, a, b): return sm((x-a)/(b-a))
D2 = np.pi/180
LEGS = ('FL', 'FR', 'HL', 'HR')
# 飞奔：各条腿落地的相位、着地时长；腾空从 .74 到 1
GAL = dict(FL=(.00, .24), FR=(.07, .24), HL=(.42, .25), HR=(.50, .24))
FLY0 = .74

def leg(H, target, l1, l2, bend):
    """平面两节骨 IK：返回膝盖位置和脚踝位置"""
    d = target-H; D = np.hypot(d[0], d[2]); Dm = min(max(D, .10), (l1+l2)*.998); u = np.array([d[0], 0, d[2]])/(D+1e-9)
    a = (l1*l1-l2*l2+Dm*Dm)/(2*Dm); h = np.sqrt(max(l1*l1-a*a, 0)); n = np.array([-u[2], 0, u[0]])*bend
    K = H+u*a+n*h; A = H+u*Dm; K[1] = H[1]+d[1]*.5; A[1] = H[1]+d[1]; return K, A
def aim(j0, j1, a0, a1):
    """把静止时 j0→j1 的骨头转到 a0→a1"""
    r = np.arctan2(j1[2]-j0[2], j1[0]-j0[0]); q = np.arctan2(a1[2]-a0[2], a1[0]-a0[0]); return Tr(a0) @ R('p', q-r) @ Tr(-j0)

class Run:
    def __init__(s, lands, x_of, ground=lambda x: 0*x, jump=None, t0=0., t1=1., idle=None, pronk=None, look=None, hz=96):
        """lands：前蹄落地时刻（递增）；jump：{第几步: 腾空高度}；idle(t)：0~1 站着不动的程度；pronk(t)：0~1 四脚齐跳；look(t)：(抬头, 转头) 角度"""
        s.lands = np.array(lands, float); s.x_of = x_of; s.ground = ground; s.jump = jump or {}
        s.idle = idle or (lambda t: 0.); s.pronk = pronk or (lambda t: 0.); s.look = look or (lambda t: (0., 0.))
        s.t0, s.hz = t0-.6, hz; n = int((t1+.4-s.t0)*hz)+1; s.T = s.t0+np.arange(n)/hz
        B = [s.body(t) for t in s.T]
        hz_ = np.array([b['z']+.35*np.sin(b['pitch'])+.35*b['chest'] for b in B]); hx = np.array([s.x_of(t) for t in s.T])
        acc = np.gradient(np.gradient(hz_, 1/hz), 1/hz); ax = np.gradient(np.gradient(hx, 1/hz), 1/hz); vx = np.gradient(hx, 1/hz)
        def spring(f, w, z, g):
            y = v = 0.; out = []
            for q in f: a = -w*w*(y-g*q)-2*z*w*v; v += a/hz; y += v/hz; out.append(y)
            return np.array(out)
        s.ear = np.clip(spring(-acc, 17, .26, .0105)-.05*np.clip(vx, 0, 4), -1.1, 1.1)      # 往下落时耳朵飘起来，跑得快往后贴
        s.ear2 = np.clip(spring(-acc, 23, .20, .0085), -1., 1.); s.tail = np.clip(spring(-acc, 20, .25, .0085), -.8, .8)
        s.bx = np.clip(spring(-ax*.0-acc*.35+np.sin(s.T*2*np.pi*2)*4, 15, .10, .012), -1.1, 1.1); s.by = np.clip(spring(np.sin(s.T*2*np.pi*1.0+.7)*6, 13, .10, .012), -.8, .8)
    def stride(s, t):
        """→ (第几步, 相位 0~1, 腾空进度或 None, 腾空时长)"""
        i = int(np.clip(np.searchsorted(s.lands, t, 'right')-1, 0, len(s.lands)-2)); a, b = s.lands[i], s.lands[i+1]
        dur = b-a; g = min(FLY0*.5, FLY0*dur); x = t-a
        if x < g: return i, max(x/g*FLY0, -.2), None, dur-g
        return i, FLY0+(1-FLY0)*(x-g)/(dur-g), (x-g)/(dur-g), dur-g
    def body(s, t):
        i, p, fly, ft = s.stride(t); k = 1-s.idle(t); pk = s.pronk(t)
        H = s.jump.get(i, .10+.0*ft); c = lambda q, n=1: np.cos(2*np.pi*n*(p-q))
        z = .030*c(.36, 2)-.022
        if fly is not None: z = z*(1-np.sin(np.pi*fly))+H*4*fly*(1-fly)
        big = np.clip((H-.10)/.5, 0, 1)
        pitch = (9.5*np.sin(2*np.pi*(p-.50)))*D2
        if fly is not None and big > 0: pitch = pitch*(1-big)+big*(17-34*fly)*D2
        chest = (-8*c(.36)+1)*D2; 
        # 四脚齐跳：落地压低、腾空舒展
        if pk > 0:
            a, b = s.lands[i], s.lands[i+1]; u = (t-a)/(b-a); g = .30; Hp = s.jump.get(i, .42)
            zp = -.10*np.sin(np.pi*min(u/g, 1))**1.2 if u < g else Hp*4*((u-g)/(1-g))*(1-(u-g)/(1-g))
            pp = (0 if u < g else (13-26*(u-g)/(1-g)))*D2; pp += (-6*np.sin(np.pi*min(u/g, 1)))*D2
            z = z*(1-pk)+zp*pk; pitch = pitch*(1-pk)+pp*pk; chest = chest*(1-pk*.8)
        return dict(z=z*k, pitch=pitch*k, chest=chest*k, p=p, fly=fly, i=i, k=k, pk=pk, big=big*k)
    def foot(s, L, t, b, hip):
        """脚踝目标（小羊自己的坐标）、蹄子的俯仰"""
        rest = JOINT[L+'3']; k, p, pk = b['k'], b['p'], b['pk']; front = L[0] == 'F'
        t0, D = GAL[L]; q = (p-t0) % 1.; v = abs(s.x_of(t+.01)-s.x_of(t-.01))/.02; dur = s.lands[b['i']+1]-s.lands[b['i']]
        S = min(v*D*.5/2, .235); off = .045 if front else -.02
        if q < D: x = S*(1-2*q/D)+off; z = 0.; h = (-24*ease(q/D, .62, 1)+10*(1-ease(q/D, 0, .22)))*D2
        else:
            u = (q-D)/(1-D); e = u-np.sin(2*np.pi*u)*.09
            x = -S+2*S*e+off; lift = (.175 if front else .150); z = lift*np.sin(np.pi*u**(.78 if front else .9))**1.15
            x += (-.085 if front else -.045)*np.sin(np.pi*u)+(.03 if front else -.05)*np.sin(2*np.pi*u)
            h = (-24-46*np.sin(np.pi*min(u*1.25, 1)))*D2*(1-ease(u, .55, 1))+10*D2*ease(u, .6, 1)
        # 大跳：前腿往前伸、后腿往后蹬
        if b['fly'] is not None and b['big'] > 0:
            f = b['fly']; w = b['big']*np.sin(np.pi*f)**.55; g_ = np.clip((s.jump.get(b['i'], 0)-1.2)/.6, 0, 1); r_ = L[1] == 'R'      # g_：特别高的那一跳，四肢全伸开
            if front: X, Z, Hh = .27+.07*g_-.05*r_, .20+.07*g_+.05*r_, (-14-20*r_)*D2
            else: X, Z, Hh = -.29-.07*g_+.05*r_, .16+.06*g_+.03*r_, (-66-10*g_)*D2
            x = x*(1-w)+X*w; z = z*(1-w)+Z*w; h = h*(1-w)+Hh*w
        if pk > 0:
            a, c = s.lands[b['i']], s.lands[b['i']+1]; u = (t-a)/(c-a); g = .30; d_ = {'FL': 0, 'FR': .02, 'HL': .03, 'HR': .05}[L]
            if u < g: X, Z, Hh = -v*(u-g*.4)*(c-a)*.55, 0, 0
            else:
                w = (u-g)/(1-g); X = (.17 if front else -.20)*np.sin(np.pi*min(1, w*1.1+d_))-(.10 if front else .10)*np.cos(np.pi*w)*(-1 if w > .5 else 1)*0; Z = (.135 if front else .10)*np.sin(np.pi*w); Hh = (-52 if front else -62)*D2*np.sin(np.pi*w)
            x = x*(1-pk)+X*pk; z = z*(1-pk)+Z*pk; h = h*(1-pk)+Hh*pk
        T = np.array([rest[0]+x*k, rest[1]*(1-.12*k), rest[2]+z*k]); return T, h*k
    def state(s, t, extra=None):
        """extra：开场等特殊动作：{'roll','headroll','crouch','neck','headp','heady'}"""
        e = extra or {}; b = s.body(t); X = s.x_of(t); k = b['k']; gz = float(s.ground(X)); slope = (float(s.ground(X+.22))-float(s.ground(X-.22)))/.44
        q = np.interp(t, s.T, np.arange(len(s.T))); j = int(min(max(q, 0), len(s.T)-2)); fr = q-j; I = lambda a: a[j]*(1-fr)+a[j+1]*fr
        cr = e.get('crouch', 0.); pitch = b['pitch']+np.arctan(slope)*.7-cr*16*D2
        G = {}; c0 = np.array([-.02, 0, .60])
        root = Tr([0, 0, b['z']-.055*k-cr*.07]) @ about(c0, R('p', pitch) @ R('r', e.get('roll', 0.)))
        G['pelvis'] = root @ about(JOINT['pelvis'], R('p', -b['chest']*.75)); G['chest'] = root @ about(JOINT['chest'], R('p', b['chest']))
        lp, ly = s.look(t); nod = 6*np.cos(2*np.pi*(b['p']-.95))*D2*k
        G['neck'] = G['chest'] @ about(JOINT['neck'], R('y', ly*.4) @ R('p', -.55*(pitch+b['chest'])+nod*.6-7*D2*k+e.get('neck', 0.)+lp*.35))
        G['head'] = G['neck'] @ about(JOINT['head'], R('y', ly*.6) @ R('r', e.get('headroll', 0.)) @ R('p', -.40*(pitch+b['chest'])-nod+lp*.65+e.get('headp', 0.)))
        w = np.sin(t*2*np.pi*4)*.32; tl = I(s.tail)
        G['tail'] = G['pelvis'] @ about(JOINT['tail'], R('y', w*(.5+.5*k)) @ R('p', -tl*.8))
        ea, e2 = I(s.ear), I(s.ear2)
        for sd, y in (('L', 1), ('R', -1)):
            fl = e.get('ear', 0.); G['ear%s1' % sd] = G['head'] @ about(JOINT['ear%s1' % sd], R('p', -ea*.62-fl) @ R('r', y*(ea*.55+fl*.5)))
            G['ear%s2' % sd] = G['ear%s1' % sd] @ about(JOINT['ear%s2' % sd], R('p', -e2*.60-fl*.5) @ R('r', y*e2*.4))
        for L in LEGS:
            par = 'chest' if L[0] == 'F' else 'pelvis'; H = apply(G[par], JOINT[L+'1']); j1, j2, j3 = JOINT[L+'1'], JOINT[L+'2'], JOINT[L+'3']
            T, h = s.foot(L, t, b, H); T[2] += max(b['z'], 0)*max(b['big'] if b['fly'] is not None else 0, b['pk']); T[2] += (float(s.ground(X+T[0]))-gz) if k > 0 else 0
            K, A = leg(H, T, np.linalg.norm(j2-j1), np.linalg.norm(j3-j2), 1 if L[0] == 'F' else -1)
            G[L+'1'] = aim(j1, j2, H, K); G[L+'2'] = aim(j2, j3, K, A); G[L+'3'] = Tr(A) @ R('p', h) @ Tr(-j3)
        return dict(P=G, x=X, z=gz, bell=(I(s.bx)-pitch*.6, I(s.by)), b=b)
