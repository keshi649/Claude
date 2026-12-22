"""字形：从字体里取轮廓 → shapely 多边形（活字、水墨“羊”、印章都用它）"""
import os
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity as af
_F = {}
class _Pen(BasePen):
    def __init__(s, gs, n=8): super().__init__(gs); s.c = []; s.n = n
    def _moveTo(s, p): s.c.append([p])
    def _lineTo(s, p): s.c[-1].append(p)
    def _curveToOne(s, a, b, c):
        p = np.array(s.c[-1][-1], float); a, b, c = map(np.array, (a, b, c))
        for t in np.linspace(0, 1, s.n+1)[1:]: s.c[-1].append(tuple((1-t)**3*p+3*(1-t)**2*t*a+3*(1-t)*t*t*b+t**3*c))
    def _qCurveToOne(s, a, b):
        p = np.array(s.c[-1][-1], float); a, b = map(np.array, (a, b))
        for t in np.linspace(0, 1, s.n+1)[1:]: s.c[-1].append(tuple((1-t)**2*p+2*(1-t)*t*a+t*t*b))
    def _closePath(s): pass
def glyph(ch, font, n=8, fit=1.):
    """一个字的多边形，居中，最长边 = fit"""
    if font not in _F: f = TTFont(font); _F[font] = (f, f.getBestCmap(), f.getGlyphSet())
    f, cm, gs = _F[font]; pen = _Pen(gs, n); gs[cm[ord(ch)]].draw(pen); g = Polygon()
    P = [Polygon(c).buffer(0) for c in pen.c if len(c) > 2]; A = [np.sign(sum(c[i][0]*c[i-1][1]-c[i-1][0]*c[i][1] for i in range(len(c)))) for c in pen.c if len(c) > 2]
    if not P: return g
    s0 = A[int(np.argmax([p.area for p in P]))]; g = unary_union([p for p, a in zip(P, A) if a == s0]); h = [p for p, a in zip(P, A) if a != s0]
    if h: g = g.difference(unary_union(h))
    x0, y0, x1, y1 = g.bounds; k = fit/max(x1-x0, y1-y0); return af.scale(af.translate(g, -(x0+x1)/2, -(y0+y1)/2), k, k, origin=(0, 0))
