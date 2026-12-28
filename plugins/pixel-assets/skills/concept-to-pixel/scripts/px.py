"""1배 도트를 찍는 도구. 그리는 코드에서 `from px import *`로 쓴다.

자리는 시안의 자(design_grid.png)에서 읽은 게임 점 그대로 적는다. 점의 한가운데가 모양 안에 들면 칠한다. 번지는 가장자리는 없다.
자리를 적는 법: "23,92! 26,86 34,76" 또는 [(23,92,1), (26,86), (34,76)]. '!'나 셋째 값 1은 모서리이고, 나머지는 매끄럽게 지나간다.

    B = Board({'k': '#120c17', 's1': '#46342a', 's2': '#644a37', 's3': '#7b5f43'})
    m = area('23,92! 34,76 48,51 97,29 143,50 166,89!')     # 큰 덩어리
    B.fill(m, 's1'); B.fill(m & area('…'), 's2')            # 그 안에 빛 받는 면
    B.line('30,90 60,84 90,70', 'k', m); B.fill(rim(m), 'k')  # 한 점 굵기의 선과 외곽
    B.grid(125, 67, FACE, KEY)                              # 얼굴은 글자 격자로 한 점씩
    B.save('out/pic.png')
"""
import json, os, sys
import numpy as np
from PIL import Image


def _size():
    p = os.path.abspath(os.path.dirname(sys.argv[0]) or '.')
    while 1:
        f = os.path.join(p, 'asset.json')
        if os.path.exists(f): return json.load(open(f, encoding='utf-8'))['canvas']
        q = os.path.dirname(p)
        if q == p: raise SystemExit('asset.json이 있는 작업 폴더 안에서 돌린다')
        p = q


W, H = _size()
_gx, _gy = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)


def _pts(s):
    if isinstance(s, str): return [(*map(float, t.rstrip('!').split(',')), t.endswith('!')) for t in s.split()]
    return [(float(p[0]), float(p[1]), len(p) > 2 and bool(p[2])) for p in s]


def _run(p, n=14):
    p = [np.array(q[:2], float) for q in p]
    if len(p) == 2: return [p[0] + (p[1] - p[0]) * i / n for i in range(n)]
    e = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; o = []
    for i in range(1, len(e) - 2):
        a, b, c, d = e[i - 1:i + 3]
        for k in range(n): t = k / n; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return o


def curve(s, closed=False):
    """모든 점을 지나는 매끄러운 길"""
    P = _pts(s)
    if closed:
        c = [i for i, q in enumerate(P) if q[2]]
        if not c: k = len(P); o = _run(P[-2:] + P + P[:2]); return np.array(o[28:28 + 14 * k])
        P = P[c[0]:] + P[:c[0]] + [P[c[0]]]
    o, cur = [], [P[0]]
    for q in P[1:]:
        cur.append(q)
        if q[2]: o += _run(cur); cur = [q]
    if len(cur) > 1: o += _run(cur)
    return np.array(o + [np.array(P[-1][:2], float)])


def area(s, straight=False):
    """닫힌 모양의 안쪽. 참거짓 판을 돌려준다. &, |, ~로 겹치고 뺀다"""
    c = np.array([q[:2] for q in _pts(s)]) if straight else curve(s, True); r = np.zeros((H, W), bool)
    for (x1, y1), (x2, y2) in zip(c, np.roll(c, -1, 0)):
        if y1 != y2: r ^= ((y1 > _gy) != (y2 > _gy)) & (_gx < (x2 - x1) * (_gy - y1) / (y2 - y1) + x1)
    return r


def trace(s, straight=False):
    """한 점 굵기의 선이 지나는 점들. ㄱ자로 겹친 군더더기 점은 뺀다"""
    c = np.array([q[:2] for q in _pts(s)]) if straight else curve(s); o = []
    for a, b in zip(c[:-1], c[1:]):
        for t in np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) * 8))):
            q = tuple(int(v) for v in np.floor(a + (b - a) * t))
            if not o or o[-1] != q: o.append(q)
    i = 1
    while i < len(o) - 1:
        a, b, d = o[i - 1:i + 2]
        if abs(a[0] - d[0]) == 1 and abs(a[1] - d[1]) == 1 and b[0] in (a[0], d[0]) and b[1] in (a[1], d[1]): o.pop(i)
        else: i += 1
    return o


def line(s, straight=False):
    """한 점 굵기 선의 참거짓 판"""
    r = np.zeros((H, W), bool)
    for x, y in trace(s, straight):
        if 0 <= x < W and 0 <= y < H: r[y, x] = True
    return r


def shift(m, dx, dy):
    r = np.zeros_like(m); ys, xs = np.nonzero(m); ys, xs = ys + dy, xs + dx; k = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W); r[ys[k], xs[k]] = True; return r


def oval(cx, cy, rx, ry): return ((_gx - cx) / rx) ** 2 + ((_gy - cy) / ry) ** 2 <= 1   # 가운데와 반지름. 항아리 아가리, 둥근 받침
def both(m, cx): x = np.arange(W); q = np.round(2 * cx - 1 - x).astype(int); return m | (m[:, np.clip(q, 0, W - 1)] & (q >= 0) & (q < W))   # 한쪽 절반만 그린 모양을 세로줄 x=cx에서 접어 양쪽으로. 점 40의 한가운데서 접으려면 40.5
def shrink(m): return m & shift(m, 1, 0) & shift(m, -1, 0) & shift(m, 0, 1) & shift(m, 0, -1)
def grow(m): return m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)
def rim(m): return m & ~shrink(m)             # 안쪽 가장자리 한 점
def thin(m, n=3):
    """n점보다 넓지 않은 가는 것: 관의 가지, 고리, 끈"""
    r = range(n + 1); f = np.all([shift(m, -i, -j) for i in r for j in r], 0); return m & ~np.any([shift(f, i, j) for i in r for j in r], 0)
def gap(m, n=3):
    """가는 것과 가는 것 사이의 n점까지의 좁은 틈. 관의 가지 사이, 고리의 구멍처럼 뒤가 비쳐야 하는 곳"""
    t = thin(m); f = lambda dx, dy: np.any([shift(t, dx * i, dy * i) for i in range(1, n + 1)], 0); return ~m & ((f(1, 0) & f(-1, 0)) | (f(0, 1) & f(0, -1)))
def halo(m, open=3): return grow(m) & ~m & ~gap(m, open) if open else grow(m) & ~m   # 바깥쪽 가장자리 한 점. 가는 것 사이의 좁은 틈은 메우지 않는다(open=0이면 모두 두른다)
def lip(m, dx, dy): return m & ~shift(m, -dx, -dy)   # (dx, dy) 쪽 가장자리만. lip(m, 0, -1)은 윗날, lip(m, 0, 1)은 밑 그늘


class Board:
    def __init__(s, pal):
        s.names = ['.'] + list(pal); s.ix = {n: i for i, n in enumerate(s.names)}; s.a = np.zeros((H, W), int)
        s.rgb = np.array([(0, 0, 0)] + [tuple(int(c.strip('#')[i:i + 2], 16) for i in (0, 2, 4)) if isinstance(c, str) else tuple(c) for c in pal.values()], int)

    def fill(s, m, c, clip=None):
        """모양을 한 색으로. 칠한 판을 돌려준다"""
        m = area(m) if not isinstance(m, np.ndarray) else m
        if clip is not None: m = m & clip
        s.a[m] = s.ix[c]; return m

    def line(s, p, c, clip=None):
        for x, y in trace(p):
            if 0 <= x < W and 0 <= y < H and (clip is None or clip[y, x]): s.a[y, x] = s.ix[c]

    def dots(s, p, c, clip=None):
        """따로 찍는 점: "12,30 14-18,31"(가로로 이은 점은 x-x)"""
        for t in p.split():
            x, y = t.split(','); a, b = (x.split('-') + [x])[:2] if '-' in x else (x, x)
            for i in range(int(a), int(b) + 1):
                if clip is None or clip[int(y), i]: s.a[int(y), i] = s.ix[c]

    def grid(s, x0, y0, rows, key, clip=None):
        """글자 격자를 한 점씩 찍는다. '.'은 그대로 두고 '_'는 비운다. key는 {'글자': '색 이름'}"""
        n = max(map(len, rows), key=[len(r) for r in rows].count); bad = [f'  {i}째 줄(y {y0 + i}) {len(r)}칸: {r}' for i, r in enumerate(rows) if len(r) != n]
        if bad: raise SystemExit(f'({x0},{y0}) 격자는 {n}칸인데 길이가 다른 줄이 있다\n' + '\n'.join(bad))
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                x, y = x0 + i, y0 + j
                if ch in '. ' or not (0 <= x < W and 0 <= y < H) or (clip is not None and not clip[y, x]): continue
                s.a[y, x] = 0 if ch == '_' else s.ix[key[ch]]

    def swap(s, m, table):
        """모양 안의 색을 바꾼다. 한 단계 어둡게: {'s3': 's2', 's2': 's1'}"""
        b = s.a.copy()
        for a, c in table.items(): s.a[m & (b == s.ix[a])] = s.ix[c]

    def erase(s, m): s.a[m] = 0
    def move(s, m, dx, dy):
        """모양 안에 칠한 것을 통째로 옮긴다"""
        q = m & (s.a > 0); v = s.a[q]; ys, xs = np.nonzero(q); s.a[q] = 0; ys, xs = ys + dy, xs + dx; k = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W); s.a[ys[k], xs[k]] = v[k]
    def drop(s, y, m=None):
        """y줄을 빼고 그 위를 한 줄 내린다. 키를 한 점 줄일 때. m을 주면 그 모양이 있는 칸만"""
        c = np.ones(W, bool) if m is None else m.any(0); s.a[1:y + 1, c] = s.a[:y, c].copy(); s.a[0, c] = 0
    def solid(s): return s.a > 0
    def of(s, *c): return np.isin(s.a, [s.ix[k] for k in c])

    def tidy(s, keep=None):
        """여덟 이웃과 모두 색이 다른 점을 둘레에서 가장 많은 색으로 덮는다. keep(강한 부위)은 건드리지 않는다. 고친 점의 수"""
        a = np.pad(s.a, 1); n = np.stack([a[1 + j:H + 1 + j, 1 + i:W + 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1) if i or j]); q = (s.a > 0) & (n != s.a).all(0) & (n > 0).all(0)
        if keep is not None: q &= ~keep
        for y, x in np.argwhere(q): v, c = np.unique(n[:, y, x], return_counts=True); s.a[y, x] = v[np.argmax(c)]
        return int(q.sum())

    def image(s):
        o = np.zeros((H, W, 4), np.uint8); m = s.a > 0; o[m, :3] = s.rgb[s.a[m]]; o[m, 3] = 255; return Image.fromarray(o, 'RGBA')

    def save(s, path=None):
        """길을 주지 않으면 이 코드가 든 폴더(src의 위)의 out/pic.png. 폴더를 통째로 복사해 돌려도 원본을 덮어쓰지 않는다"""
        if path is None: d = os.path.abspath(os.path.dirname(sys.argv[0]) or '.'); path = os.path.join(os.path.dirname(d) if os.path.basename(d) == 'src' else d, 'out', 'pic.png')
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); s.image().save(path); json.dump({'#%02x%02x%02x' % tuple(int(v) for v in s.rgb[i]): n for n, i in s.ix.items() if i}, open(os.path.splitext(path)[0] + '.pal.json', 'w', encoding='utf-8'), ensure_ascii=False); print(path, f'색 {len(np.unique(s.a[s.a > 0]))}가지')
