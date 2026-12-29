"""1배 도트를 찍는 도구. 그리는 코드에서 `from px import *`로 쓴다.

자리는 시안의 자(design_grid.png)에서 읽은 게임 점 그대로 적는다. 점의 한가운데가 모양 안에 들면 칠한다. 번지는 가장자리는 없다.
자리를 적는 법: "23,92! 26,86 34,76" 또는 [(23,92,1), (26,86), (34,76)]. '!'나 셋째 값 1은 모서리이고, 나머지는 매끄럽게 지나간다.

    B = Board({'k': '#120c17', 's1': '#46342a', 's2': '#644a37', 's3': '#7b5f43'})
    m = area('23,92! 34,76 48,51 97,29 143,50 166,89!')     # 큰 덩어리
    B.fill(m, 's1'); B.fill(m & area('…'), 's2')            # 그 안에 빛 받는 면
    B.line('30,90 60,84 90,70', 'k', m); B.fill(rim(m), 'k')  # 한 점 굵기의 선과 외곽
    B.grid(125, 67, FACE, KEY)                              # 얼굴은 글자 격자로 한 점씩
    B.save('out/pic.png')

이어 붙이는 그림(asset.json에 wrap이 있는 바닥, 벽, 먼 풍경)이면 오른쪽 끝을 넘은 점이 왼쪽에서 들어온다. 자리를 판 밖까지 그대로 적으면 이음새가 저절로 맞는다.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw


def _asset():
    p = os.path.abspath(os.path.dirname(sys.argv[0]) or '.')
    while 1:
        f = os.path.join(p, 'asset.json')
        if os.path.exists(f): return json.load(open(f, encoding='utf-8'))
        q = os.path.dirname(p)
        if q == p: raise SystemExit('asset.json이 있는 작업 폴더 안에서 돌린다')
        p = q


_J = _asset(); W, H = _J['canvas']; WRAP = _J.get('wrap') or ''   # 이어 붙는 쪽: 'x', 'y', 'xy'. 인물과 소품은 없다
_gx, _gy = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)


def _fold(x, y):
    """이어 붙는 쪽으로 나간 자리는 반대편에서 들어온다. (x, y, 판 안인가)"""
    if 'x' in WRAP: x = x % W
    if 'y' in WRAP: y = y % H
    return x, y, (y >= 0) & (y < H) & (x >= 0) & (x < W)


def _near(d, n, on): return (d + n / 2) % n - n / 2 if on in WRAP else d   # 이어 붙는 쪽으로는 가까운 쪽으로 돌아서 잰 거리
def _pad(a, mode):
    """둘레를 한 점 늘린다. 이어 붙는 쪽은 반대편의 것으로"""
    for ax, k in ((0, 'y'), (1, 'x')): p = [(0, 0), (0, 0)]; p[ax] = (1, 1); a = np.pad(a, p, 'wrap' if k in WRAP else mode)
    return a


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
    c = np.array([q[:2] for q in _pts(s)]) if straight else curve(s, True); (a, b), (u, v) = np.floor(c.min(0)).astype(int), np.ceil(c.max(0)).astype(int) + 1; gx, gy = np.meshgrid(np.arange(a, u) + .5, np.arange(b, v) + .5); t = np.zeros(gx.shape, bool)
    for (x1, y1), (x2, y2) in zip(c, np.roll(c, -1, 0)):
        if y1 != y2: t ^= ((y1 > gy) != (y2 > gy)) & (gx < (x2 - x1) * (gy - y1) / (y2 - y1) + x1)
    ys, xs = np.nonzero(t); return _put(xs + a, ys + b)


def _put(x, y): r = np.zeros((H, W), bool); x, y, k = _fold(x, y); r[y[k], x[k]] = True; return r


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
    p = np.array(trace(s, straight)); return _put(p[:, 0], p[:, 1])


def shift(m, dx, dy): ys, xs = np.nonzero(m); return _put(xs + dx, ys + dy)
def oval(cx, cy, rx, ry): return (_near(_gx - cx, W, 'x') / rx) ** 2 + (_near(_gy - cy, H, 'y') / ry) ** 2 <= 1   # 가운데와 반지름. 항아리 아가리, 둥근 받침
def both(m, cx): x = np.arange(W); q = np.round(2 * cx - 1 - x).astype(int); q = q % W if 'x' in WRAP else q; return m | (m[:, np.clip(q, 0, W - 1)] & (q >= 0) & (q < W))   # 한쪽 절반만 그린 모양을 세로줄 x=cx에서 접어 양쪽으로. 점 40의 한가운데서 접으려면 40.5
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


# ---------- 바닥, 벽, 먼 풍경 ----------
def box(x, y, w, h): i, j = np.meshgrid(np.arange(x, x + w), np.arange(y, y + h)); return _put(i.ravel(), j.ravel())   # 네모. 벽돌, 널, 단


def _split(n, v, gap, g):
    """길이 n을 v쯤 되는 조각으로 꼭 맞게 나눈다. 조각마다 뒤에 gap이 붙는다"""
    if isinstance(v, list): L = np.array(v * max(1, round(n / (sum(v) + gap * len(v))))); k = len(L)   # 정한 차례를 되풀이한다
    else: a, b = v if isinstance(v, tuple) else (v, v); k = max(1, round(n / ((a + b) / 2 + gap))); L = g.integers(a, b + 1, k)
    d = n - k * gap - L.sum(); L = L + d // k; L[g.permutation(k)[:d % k]] += 1; return [int(v) for v in L]


def courses(y0, y1, h, w, gap=1, seed=1):
    """벽돌, 다듬은 돌, 널을 y0에서 y1까지 단마다 어긋나게 쌓은 판들의 목록. h는 한 단의 높이, w는 길이, gap은 줄눈. h와 w는 (11, 15)처럼 범위로 주면 크기가 섞인다. 높이와 너비에 남는 자리 없이 꼭 맞춘다. 벽돌은 w를 목록으로 준다: [23]이면 같은 길이, [23, 11]이면 긴 것과 짧은 것이 번갈아 놓이고, 단마다 반씩 어긋난다(세로로도 이어지면 단이 짝수여야 맞물린다). 줄눈은 먼저 바탕을 줄눈 색으로 칠해 두면 드러난다"""
    g = np.random.default_rng(seed); o = []; y = y0; last = np.zeros(1)
    for i, t in enumerate(_split(y1 - y0, h, gap, g)):
        L = _split(W, w, gap, g); J = np.cumsum(np.array(L) + gap); x = i % 2 * (sum(w) + gap * len(w)) // 2 if isinstance(w, list) else max(range(max(L) + gap), key=lambda s: np.abs((J[:, None] + s - last + W / 2) % W - W / 2).min() + g.random() * .9); last = J + x   # 줄눈이 윗단의 줄눈과 가장 멀어지는 자리에서 시작한다
        for k in L: o += [m for m in ([box(x, y, k, t)] if 'x' in WRAP else [box(x, y, k, t), box(x - W, y, k, t)]) if m.any()]; x += k + gap
        y += t + gap
    return o


def _wave(r, seed, n=6):
    """꺾인 물결의 합. 판을 넘어가면 처음으로 이어지고, 잔물결일수록 얕아 조각이 찢어지지 않는다"""
    g = np.random.default_rng(seed); o = w = 0
    for l in np.linspace(12, 48, n): a = g.uniform(0, 2 * np.pi); o = o + l * np.arcsin(np.sin(2 * np.pi * (round(np.cos(a) * W / l) * _gx / W + round(np.sin(a) * H / l) * _gy / H) + g.uniform(0, 7))); w += l * l
    return o * r / w ** .5


def cells(s, flat=1., rough=0, seed=1):
    """점마다 하나씩, 빈틈없이 맞물린 조각들의 판을 목록으로 돌려준다. 자갈, 갈라진 흙, 비늘(각진 돌판은 slabs). flat은 세로로 눌린 정도(비스듬히 보는 바닥 .7), rough는 변이 구불거리는 정도(0은 곧은 변, 자갈 1, 갈라진 흙 2~3. 4부터는 찢어진다)
    조각의 번호를 out/cells.png에 그려 둔다. 점마다 하나씩이면 줄이 늘 세 갈래로 만나 벌집이 된다. crack으로 쪼개고, 몇은 C[3] | C[7]처럼 합친다. 사이의 줄은 seams로 긋는다"""
    P = np.array([q[:2] for q in _pts(s)]); gx, gy = (_gx + _wave(rough, seed), _gy + _wave(rough, seed + 99)) if rough else (_gx, _gy); o = np.argmin(np.stack([np.hypot(_near(gx - x, W, 'x'), _near(gy - y, H, 'y') / flat) for x, y in P]), 0); C = [o == i for i in range(len(P))]
    _number(C); return C


def slabs(w, h, chip=.3, seed=1):
    """각진 돌판의 판. 큰 칸을 곧은 금으로 되풀이해 가른다. 변이 곧고, 모서리가 각지고, 줄 하나가 다른 줄의 옆구리에 가 닿는다. 깔린 돌판, 깨진 바닥, 바위벽. 둥근 자갈이나 갈라진 흙은 cells
    w, h는 큰 판의 너비와 높이, chip은 한쪽 끝이 떨어져 작은 조각이 붙은 판의 몫. seed를 바꾸면 짜임이 바뀐다. 조각의 번호를 out/cells.png에 그려 둔다"""
    g = np.random.default_rng(seed); n, k, a = max(1, round(W / w / 1.9)), max(1, round(H / h / 1.9)), w * h * .8; P = [((i + j % 2 / 2 + g.uniform(-.22, .22)) * W / n, (j + g.uniform(-.22, .22)) * H / k) for j in range(k) for i in range(n)]
    o = np.argmin(np.stack([np.hypot(_near(_gx - x, W, 'x') / w, _near(_gy - y, H, 'y') / h) for x, y in P]), 0); Q = [o == i for i in range(len(P))]; C = []

    def cut(m, lo, hi):   # 긴 쪽을 가로질러 한 번 가른다. 네 번 그어 보고 두 조각이 가장 덜 길쭉한 금을 고른다
        y, x = np.argwhere(m).T; x, y = _near(x - x[0], W, 'x') / w, _near(y - y[0], H, 'y') / h; x, y, best = x - x.mean(), y - y.mean(), None; e = np.linalg.eigh(np.cov(x, y))[1][:, 1]
        for _ in range(4):
            t = np.arctan2(e[1], e[0]) + g.uniform(-.4, .4) + np.pi * g.integers(2); u, v = x * np.cos(t) + y * np.sin(t), y * np.cos(t) - x * np.sin(t); u = u + g.uniform(-.3, .3) * np.abs(v - g.uniform(-.5, .5) * v.std()); s = u > np.quantile(u, 1 - g.uniform(lo, hi))
            r = min(np.divide(*np.linalg.eigvalsh(np.cov(x[q], y[q]))) for q in (s, ~s))
            if best is None or r > best[0]: best = r, s
        q = m.copy(); q[m] = best[1]; return q, m & ~q
    while Q:
        m = Q.pop()
        if m.sum() > 1.5 * a * g.uniform(.65, 1.3): Q += cut(m, .36, .64)
        else: C.append(m)
    for i in range(len(C)):
        if g.random() < chip and C[i].sum() > a / 2: q, C[i] = cut(C[i], .14, .26); C += cut(q, .4, .6) if g.random() < .6 and q.sum() > a / 6 else [q]
    C = [_parts(m)[0] for m in C]; rest = ~np.any(C, 0)
    while rest.any():   # 금이 휘어 떨어져 나온 부스러기는 맞닿은 조각에 준다
        for i, m in enumerate(C): C[i] = m | grow(m) & rest; rest &= ~C[i]
    _number(C); return C


def share(C, tones, seed=1):
    """조각마다 색 이름 하나씩. tones에 적은 비율대로 나눈다(어두운 것부터: ['s1', 's2', 's2', 's3']이면 절반이 s2). 맞닿은 조각끼리 같은 색이 적고, 흐리게 봐도 밝은 조각이 한데 몰리지 않는다
    몰리면 깔았을 때 얼룩으로 줄지어 선다. for m, c in zip(S, share(S, […])): B.fill(m, c)"""
    g = np.random.default_rng(seed); n = len(C); U = list(dict.fromkeys(tones)); a = np.array([m.sum() for m in C], float); L = np.full((H, W), -1); T = np.zeros((n, n))
    for i, m in enumerate(C): L[m] = i
    p = _pad(L, 'edge')
    for q in (p[1:-1, 2:], p[2:, 1:-1]): k = (q != L) & (q >= 0) & (L >= 0); np.add.at(T, (L[k], q[k]), 1)
    T = (T + T.T) / max(T.sum(), 1); s = .4 * ((a ** 2).sum() / a.sum()) ** .5; K = np.exp(-2 * (np.pi * s) ** 2 * (np.fft.fftfreq(H)[:, None] ** 2 + np.fft.fftfreq(W)[None] ** 2))
    F = np.stack([np.fft.ifft2(np.fft.fft2(m) * K).real[::4, ::4].ravel() for m in C]); Q = 4 * F @ F.T / F.shape[1]; v = g.permutation(np.resize([U.index(c) for c in tones], n)); r = Q @ (v - (a @ v) / a.sum())
    for i, j in g.integers(0, n, (120 * n, 2)):   # 둘씩 바꿔 보고 나아지면 둔다
        x = v[j] - v[i]
        if x and 2 * x * (r[i] - r[j]) + x * x * (Q[i, i] + Q[j, j] - 2 * Q[i, j]) + 2 * ((T[i] - T[j]) @ ((v == v[j]) * 1. - (v == v[i])) - 2 * T[i, j]) < -1e-9: v[i], v[j] = v[j], v[i]; r += x * (Q[i] - Q[j])
    return [U[k] for k in v]


def _parts(m):
    """변으로 이어진 덩어리들. 큰 것부터"""
    left = set(map(tuple, np.argwhere(m).tolist())); o = []
    while left:
        P = [min(left)]; left.remove(P[0])
        for y, x in P:   # 따라가며 P가 늘어난다
            for v, u in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                q = v % H if 'y' in WRAP else v, u % W if 'x' in WRAP else u
                if q in left: left.remove(q); P.append(q)
        r = np.zeros((H, W), bool); r[tuple(np.array(P).T)] = True; o.append(r)
    return sorted(o, key=lambda r: -r.sum())


def _snap(C, p):
    """금의 두 끝을 가까운 변에 맞춘다. 마지막 조각에 조금 들어갔으면 물리고, 깊이 들어갔으면 건너편 변까지 곧게 늘인다"""
    def at(x, y): x, y, k = _fold(np.array([x]), np.array([y])); return next((i for i, m in enumerate(C) if m[int(y[0]), int(x[0])]), -1) if k[0] else -1
    for _ in range(2):   # 뒤집어 가며 두 끝을 한 번씩
        p = p[::-1]; I = [at(*q) for q in p]; k = next((n for n, i in enumerate(I[::-1]) if i != I[-1]), 0); (x0, y0), (x1, y1) = p[-min(8, len(p))], p[-1]; d = np.hypot(x1 - x0, y1 - y0) or 1; n = 1
        while n < 99 and at(int(np.floor(x1 + .5 + (x1 - x0) / d * n)), int(np.floor(y1 + .5 + (y1 - y0) / d * n))) == I[-1]: n += 1
        p = p[:-k] if 0 < k <= n else p + trace([(x1 + .5, y1 + .5), (x1 + .5 + (x1 - x0) / d * n, y1 + .5 + (y1 - y0) / d * n)], True)[1:]
    q = np.array(p); return _put(q[:, 0], q[:, 1])


def crack(C, s):
    """손으로 그은 금을 따라 조각을 쪼갠다. 한 줄에 금 하나. 끝은 가까운 변에 저절로 붙어 T자로 멎으니 벌집이 깨진 돌이 된다. 여러 조각을 가로질러도 된다
    큰 쪽이 제 번호를 지키고 떨어져 나온 쪽은 목록 끝에 붙는다. 그래서 금을 맨 뒤에 더 적으면 앞의 번호가 밀리지 않는다"""
    C = list(C)
    for t in filter(None, map(str.strip, s.splitlines())):
        b = _snap(C, trace(t)); n = len(C)
        for i in range(n):
            P = [p for p in _parts(C[i] & ~b) if p.sum() > 6] if (C[i] & b).any() else []
            if len(P) < 2: continue
            rest = C[i] & ~np.any(P, 0)
            while rest.any():   # 금이 지나간 점은 맞닿은 쪽에 돌려준다. 줄은 나중에 seams가 긋는다
                k = rest.sum()
                for j, p in enumerate(P): P[j] = p | grow(p) & rest; rest &= ~P[j]
                if rest.sum() == k: P[0] = P[0] | rest; break
            C[i] = P[0]; C += P[1:]
        if len(C) == n: print('아무 조각도 가르지 못한 금:', t)
    _number(C); return C


def _span(v, on):
    """차지한 칸의 처음부터 끝까지. 이어 붙는 쪽이면 가장 넓은 빈 데를 뺀 나머지. (처음, 길이)"""
    i = np.nonzero(v)[0]
    if on not in WRAP: return int(i[0]), int(i[-1] - i[0]) + 1
    g = np.diff(np.r_[i, i[0] + len(v)]); k = int(g.argmax()); return int(i[(k + 1) % len(i)]), int(len(v) - g[k] + 1)


def _number(C):
    """조각의 번호를 out/cells.png에 적고, 큰 조각의 크기를 찍는다. 문서에 적힌 크기와 맞는지 여기서 본다"""
    z = max(2, min(8, 1200 // max(W, H))); o = np.zeros((H, W, 3), np.uint8); c = np.random.default_rng(1).integers(50, 125, (len(C), 3)); B = []
    for i, m in enumerate(C): o[m] = c[i]; B.append(_span(m.any(0), 'x') + _span(m.any(1), 'y') + (int(m.sum()),) if m.any() else (0,) * 5)
    im = Image.fromarray(o).resize((W * z, H * z), 0); d = ImageDraw.Draw(im)
    for i, (x, w, y, h, n) in enumerate(B):
        if n: d.text(((x + w / 2) % W * z - 5, (y + h / 2) % H * z - 6), str(i), fill='white')
    im.save(os.path.join(_out(), 'cells.png')); B = sorted((b for b in B if b[4]), key=lambda b: -b[4]); k = int(np.searchsorted(np.cumsum([b[4] for b in B]), sum(b[4] for b in B) / 2)) + 1; big = B[:k]
    print(f'조각 {len(B)}개. 넓이의 절반을 차지하는 큰 것 {k}개는 너비 {np.median([b[1] for b in big]):.0f}, 높이 {np.median([b[3] for b in big]):.0f}쯤. 그 넓이의 4분의 1이 안 되는 잔 것 {sum(b[4] < np.median([b[4] for b in big]) / 4 for b in B)}개')


def seams(C, w=1):
    """조각들이 맞닿는 줄. w는 굵기. 온 바닥에 같은 굵기, 같은 색으로 긋지 않는다. 까만 줄은 rift로 긋고, 꼭 벌어져야 할 자리는 along으로 더한다"""
    L = np.full((H, W), -1)
    for i, m in enumerate(C): L[m] = i
    p = _pad(L, 'edge'); q = (L != p[1:-1, 2:]) | (L != p[2:, 1:-1])
    for _ in range((w - 1) // 2): q = grow(q)
    return q if w % 2 else q | shift(q, 1, 0) | shift(q, 0, 1)


def _hum(l0, l1, seed, n=7):
    """잔잔한 물결의 합. 물결의 길이가 l0에서 l1점쯤이고, 판을 넘어가면 처음으로 이어진다"""
    g = np.random.default_rng(seed); o = w = 0
    for l in np.linspace(l0, l1, n): a = g.uniform(0, 2 * np.pi); i, j = round(np.cos(a) * W / l), round(np.sin(a) * H / l); o = o + l * np.sin(2 * np.pi * ((i or not j) * _gx / W + j * _gy / H) + g.uniform(0, 7)); w += l * l / 2
    return o / w ** .5


def blot(part, size=30, seed=1):
    """온 그림에 흩어진 얼룩. 넓이의 part쯤(.2면 5분의 1)을 덮고, 얼룩 하나가 size점쯤이고, 이음새에서도 이어진다. 돌 겉의 바랜 자리, 물때가 낀 데, 눈이 남은 데(이끼는 tufts). seed를 바꾸면 자리가 바뀐다"""
    o = _hum(size * 1.2, size * 4, seed, 24) + .22 * _hum(max(4, size / 5), max(7, size / 2), seed + 50, 12); m = o >= np.quantile(o, 1 - part)
    for v in (True, False):   # 부스러기를 지우고 작은 구멍을 메운다
        for q in _parts(m == v):
            if q.sum() < size: m = m & ~q if v else m | q
    return m


def rift(C, w=6, part=.75, size=40, seed=1):
    """조각 사이의 까만 줄. 굵기가 자리마다 다르다: 줄의 part만큼이 까맣고, 그 대부분은 한두 점이고, 드문드문 w점까지 벌어졌다가 다시 좁아진다. 나머지 줄은 닫혀 있다
    size는 한 번 벌어진 데가 이어지는 길이. seed를 바꾸면 벌어지는 자리가 바뀐다"""
    L = [seams(C), seams(C, 2)]
    for n in range(2, w): m = L[n - 2]; L.append(grow(m) if n % 4 < 2 else grow(m) | shift(m, 1, 1) | shift(m, -1, 1) | shift(m, 1, -1) | shift(m, -1, -1))
    o = _hum(size * 1.3, size * 2.6, seed) + .3 * _hum(size * .4, size * .7, seed + 50); t, u = np.quantile(o[L[0]], (1 - part, .99)); v = np.clip((o - t) / (u - t), 0, 1) ** 1.6 * (w - 1) * (1 + .3 * _hum(6, 14, seed + 90)) + 1
    G = np.any([m & (o > t) & (v >= n + 1) for n, m in enumerate(L)], 0); P = [q for q in _parts(G) if q.sum() > 2 * w]; return np.any(P, 0) if P else G & False


def along(m, s, w=1, seed=0):
    """줄 m(seams나 line)을 따라 s의 점들 곁을 차례로 지나는 길. 금이 지나가는 데만 까맣게 할 때 쓴다
    w를 주면 벌어진 틈이 된다: 가운데가 w점쯤으로 가장 넓고, 두 끝은 한 점으로 닫혀 본래의 줄로 이어지고, 가장자리가 들쭉날쭉하다. seed를 바꾸면 꼴이 달라진다"""
    q = np.argwhere(m); o = []; P = [tuple(q[np.argmin(_near(q[:, 1] - x, W, 'x') ** 2 + _near(q[:, 0] - y, H, 'y') ** 2)].tolist()) for x, y, _ in _pts(s)]
    for a, b in zip(P, P[1:]):
        D = {a: None}; Q = [a]
        for y, x in Q:
            for v, u in ((y, x + 1), (y, x - 1), (y + 1, x), (y - 1, x), (y + 1, x + 1), (y + 1, x - 1), (y - 1, x + 1), (y - 1, x - 1)):
                t = v % H if 'y' in WRAP else v, u % W if 'x' in WRAP else u
                if 0 <= t[0] < H and 0 <= t[1] < W and m[t] and t not in D: D[t] = (y, x); Q.append(t)
            if b in D: break
        if b not in D: raise SystemExit(f'줄이 끊겨 있어 ({b[1]},{b[0]})까지 따라갈 수 없다')
        r = [b]
        while D[r[-1]]: r.append(D[r[-1]])
        o += r[::-1][len(o) > 0:]
    y, x = np.array(o or P).T; r = _put(x, y); n = len(x)
    if w > 1 and n > 1:
        g = np.random.default_rng(seed + n); k = max(3, n // 6 + 1); R = g.uniform(.35, 1.1, (2, k)); d = np.full((H, W), 1e9); e = np.zeros((H, W))   # 여섯 점쯤마다, 길의 양쪽이 따로 넓어졌다 좁아진다
        for i in range(n):
            dx, dy = _near(_gx - x[i] - .5, W, 'x'), _near(_gy - y[i] - .5, H, 'y'); a = np.hypot(dx, dy); b = a < d; j, l = max(0, i - 3), min(n - 1, i + 3); z = int(i / n * k); d[b] = a[b]
            e[b] = np.where(_near(x[l] - x[j], W, 'x') * dy > _near(y[l] - y[j], H, 'y') * dx, R[0, z], R[1, z])[b] * w / 2 * np.sin(np.pi * (i + .5) / n) ** .5
        r |= d <= e
    return r


def tufts(G, n=12, size=20, seed=1):
    """벌어진 틈 G의 한쪽 변에 기대어 앉은 무더기를 n개까지: 이끼, 마른 풀, 쓸려 온 낙엽. 하나가 size점쯤이고, 크기가 다른 작은 덩이 여덟이 변을 따라 겹쳐 끝으로 갈수록 작다
    무더기끼리 떨어져 있어 덩굴처럼 이어지지 않고, 건너편의 까만 줄은 남는다. 좁은 틈은 건너뛰니 넓게 벌어진 데가 모자라면 n보다 적게 나온다"""
    q = shrink(G); z = blot(.5, 40, seed + 5); e = np.argwhere(q & (~shift(q, 1, 1) & z | ~shift(q, -1, -1) & ~z)); g = np.random.default_rng(seed); h = size / 2; P = []; M = G & False
    far = lambda p, q: np.hypot(_near(q[..., 1] - p[1], W, 'x'), _near(q[..., 0] - p[0], H, 'y'))
    for p in e[g.permutation(len(e))]:
        if len(P) == n: break
        d = far(p, e)
        if (d < h).sum() < 1.4 * h or any(far(p, o) < .9 * size for o in P): continue
        P.append(p)
        for i in g.permutation(np.nonzero(d < h)[0])[:8]: r = (.34 * h - .25 * d[i]) * g.uniform(.6, 1.1); x, y = e[i][::-1] + .5 + g.uniform(-.15, .15, 2) * h; M |= oval(x, y, r * 1.4, r * .7)
    return M & grow(grow(G)) & ~(rim(M) & blot(.35, 2, seed + 9))   # 돌 위로는 두 점까지만 번지고, 변은 군데군데 이가 빠진다


def below(s):
    """이 선 아래 전부: 산줄기, 안개의 윗선, 땅의 겉. 왼쪽부터 적는다. 가로로 이어지면 오른쪽 끝이 왼쪽 끝으로 매끄럽게 넘어간다"""
    P = _pts(s); P = [(x + W * i, y, c) for i in (-1, 0, 1) for x, y, c in P] if 'x' in WRAP else P; c = curve(P); o = np.argsort(c[:, 0], kind='stable'); return _gy >= np.interp(_gx[0], c[o, 0], c[o, 1])


_M = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
def fade(y0, y1): return np.clip((_gy - y0) / (y1 - y0), 0, 1)   # 줄 y0에서 0, y1에서 1. 거꾸로도 된다
def mesh(k): return (_M[np.arange(H)[:, None] % 4, np.arange(W) % 4] + .5) / 16 < k   # 두 색을 섞어 찍는 점무늬. k는 채우는 몫: .5, fade(40, 90), fade(90, 40) * .6


def stack(layers):
    """먼 풍경의 겹. {'하늘': 판, '먼 산': 판}을 먼 것부터 적는다. 겹마다 out/<이름>.png로, 모두 겹친 것을 out/pic.png로 낸다"""
    d = _out(); o = Image.new('RGBA', (W, H)); pal = {}
    for n, b in layers.items(): b.save(os.path.join(d, n + '.png')); o.alpha_composite(b.image()); pal.update(b.table())
    o.save(os.path.join(d, 'pic.png')); _dump(os.path.join(d, 'pic.pal.json'), pal); _dump(os.path.join(d, 'layers.json'), list(layers)); print(os.path.join(d, 'pic.png'), f'겹 {len(layers)}장')


def _out(): d = os.path.abspath(os.path.dirname(sys.argv[0]) or '.'); d = os.path.join(os.path.dirname(d) if os.path.basename(d) == 'src' else d, 'out'); os.makedirs(d, exist_ok=True); return d
def _dump(p, j):
    with open(p, 'w', encoding='utf-8') as f: json.dump(j, f, ensure_ascii=False)


class Board:
    def __init__(s, pal):
        s.names = ['.'] + list(pal); s.ix = {n: i for i, n in enumerate(s.names)}; s.a = np.zeros((H, W), int); s.h = np.zeros((H, W)); s.n = np.zeros((2, H, W))
        s.rgb = np.array([(0, 0, 0)] + [tuple(int(c.strip('#')[i:i + 2], 16) for i in (0, 2, 4)) if isinstance(c, str) else tuple(c) for c in pal.values()], int)

    def fill(s, m, c, clip=None):
        """모양을 한 색으로. 칠한 판을 돌려준다"""
        m = area(m) if not isinstance(m, np.ndarray) else m
        if clip is not None: m = m & clip
        s.a[m] = s.ix[c]; return m

    def line(s, p, c, clip=None):
        for x, y in trace(p):
            x, y, k = _fold(x, y)
            if k and (clip is None or clip[y, x]): s.a[y, x] = s.ix[c]

    def dots(s, p, c, clip=None):
        """따로 찍는 점: "12,30 14-18,31"(가로로 이은 점은 x-x)"""
        for t in p.split():
            x, y = t.split(','); a, b = (x.split('-') + [x])[:2] if '-' in x else (x, x)
            for i in range(int(a), int(b) + 1):
                u, v, k = _fold(i, int(y))
                if k and (clip is None or clip[v, u]): s.a[v, u] = s.ix[c]

    def grid(s, x0, y0, rows, key, clip=None):
        """글자 격자를 한 점씩 찍는다. '.'은 그대로 두고 '_'는 비운다. key는 {'글자': '색 이름'}"""
        n = max(map(len, rows), key=[len(r) for r in rows].count); bad = [f'  {i}째 줄(y {y0 + i}) {len(r)}칸: {r}' for i, r in enumerate(rows) if len(r) != n]
        if bad: raise SystemExit(f'({x0},{y0}) 격자는 {n}칸인데 길이가 다른 줄이 있다\n' + '\n'.join(bad))
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                x, y, k = _fold(x0 + i, y0 + j)
                if ch in '. ' or not k or (clip is not None and not clip[y, x]): continue
                s.a[y, x] = 0 if ch == '_' else s.ix[key[ch]]

    def swap(s, m, table):
        """모양 안의 색을 바꾼다. 한 단계 어둡게: {'s3': 's2', 's2': 's1'}"""
        b = s.a.copy()
        for a, c in table.items(): s.a[m & (b == s.ix[a])] = s.ix[c]

    def erase(s, m): s.a[m] = 0
    def move(s, m, dx, dy):
        """모양 안에 칠한 것을 통째로 옮긴다"""
        q = m & (s.a > 0); v = s.a[q]; ys, xs = np.nonzero(q); s.a[q] = 0; xs, ys, k = _fold(xs + dx, ys + dy); s.a[ys[k], xs[k]] = v[k]
    def drop(s, y, m=None):
        """y줄을 빼고 그 위를 한 줄 내린다. 키를 한 점 줄일 때. m을 주면 그 모양이 있는 칸만"""
        c = np.ones(W, bool) if m is None else m.any(0); s.a[1:y + 1, c] = s.a[:y, c].copy(); s.a[0, c] = 0
    def solid(s): return s.a > 0
    def of(s, *c): return np.isin(s.a, [s.ix[k] for k in c])

    def tidy(s, keep=None, least=1):
        """여덟 이웃과 모두 색이 다른 점을 둘레에서 가장 많은 색으로 덮는다. keep(강한 부위)은 건드리지 않는다. 고친 점의 수.
        least를 주면 그보다 작은 색 조각도 덮는다: 바위 결이나 흙처럼 셈으로 흩은 것에. 비스듬한 한 점 줄과 점무늬도 토막으로 보여 지워지니, 줄과 mesh를 놓기 전에 부르거나 keep으로 지킨다"""
        a = _pad(s.a, 'constant'); n = np.stack([a[1 + j:H + 1 + j, 1 + i:W + 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1) if i or j]); q = (s.a > 0) & (n != s.a).all(0) & (n > 0).all(0)
        if keep is not None: q &= ~keep
        for y, x in np.argwhere(q): v, c = np.unique(n[:, y, x], return_counts=True); s.a[y, x] = v[np.argmax(c)]
        k = int(q.sum())
        for _ in range(9 if least > 1 else 0):   # 덮은 자리가 다시 작은 조각으로 남기도 하므로 없어질 때까지 훑는다
            seen = s.a == 0; n = 0
            for y, x in np.argwhere(~seen):
                if seen[y, x]: continue
                P = [(y, x)]; seen[y, x] = True; E = []; c = s.a[y, x]
                for j, i in P:   # 이어진 같은 색을 따라가며 P가 늘어난다
                    for v, u in ((j - 1, i), (j + 1, i), (j, i - 1), (j, i + 1)):
                        v, u = v % H if 'y' in WRAP else v, u % W if 'x' in WRAP else u
                        if not (0 <= v < H and 0 <= u < W) or not s.a[v, u]: continue
                        if s.a[v, u] != c: E.append(s.a[v, u])
                        elif not seen[v, u]: seen[v, u] = True; P.append((v, u))
                if len(P) < least and E and (keep is None or not any(keep[p] for p in P)): j, i = np.array(P).T; v, u = np.unique(E, return_counts=True); s.a[j, i] = v[np.argmax(u)]; n += len(P)
            k += n
            if not n: break
        return k

    def lift(s, m, h=1., edge=1):
        """높낮이. 모양을 h점 올린다(빼면 판다). 가장자리 edge점에 걸쳐 둥글어진다. 색은 그대로 둔다. 노멀맵을 쓰는 게임에서만 적는다"""
        for i in range(edge): k = shrink(m); s.h[m & ~k] += h * (i + 1) / (edge + 1); m = k
        s.h[m] += h
    def lean(s, m, dx, dy): s.n[0][m] += dx; s.n[1][m] -= dy   # 모양을 통째로 조금 기울인다. (.15, 0)은 오른쪽을, (0, -.15)는 위를 본다. 돌판마다 다르게 주면 불빛이 지나갈 때 저마다 따로 밝아진다

    def normal(s):
        """높낮이에서 노멀맵: 빨강은 오른쪽, 초록은 위(asset.json의 normal이 "-y"면 아래), 파랑은 앞"""
        p = _pad(s.h, 'edge'); x = (p[1:-1, :-2] - p[1:-1, 2:]) / 2 + s.n[0]; y = (p[2:, 1:-1] - p[:-2, 1:-1]) / 2 + s.n[1]; n = np.stack([x, -y if _J.get('normal') == '-y' else y, np.ones((H, W))], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        return Image.fromarray(np.dstack([np.round(127.5 + n * 127.5), np.where(s.a > 0, 255, 0)]).astype(np.uint8), 'RGBA')

    def image(s):
        o = np.zeros((H, W, 4), np.uint8); m = s.a > 0; o[m, :3] = s.rgb[s.a[m]]; o[m, 3] = 255; return Image.fromarray(o, 'RGBA')

    def table(s): return {'#%02x%02x%02x' % tuple(int(v) for v in s.rgb[i]): n for n, i in s.ix.items() if i}
    def save(s, path=None):
        """길을 주지 않으면 이 코드가 든 폴더(src의 위)의 out/pic.png. 폴더를 통째로 복사해 돌려도 원본을 덮어쓰지 않는다. 높낮이를 적었으면 노멀맵도 곁에 낸다"""
        path = path or os.path.join(_out(), 'pic.png'); b = os.path.splitext(path)[0]; os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); s.image().save(path); _dump(b + '.pal.json', s.table())
        if s.h.any() or s.n.any(): s.normal().save(b + '_normal.png')
        print(path, f'색 {len(np.unique(s.a[s.a > 0]))}가지')
