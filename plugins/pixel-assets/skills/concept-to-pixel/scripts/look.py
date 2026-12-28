#!/usr/bin/env python3
"""그린 그림을 시안과 견줘 재고, 눈으로 볼 그림을 만든다. 볼 그림은 모두 <작가 폴더>/look/에 나온다.

python look.py <작가 폴더> [--step 3]           재기. 볼 그림도 함께 낸다. --step을 주면 그 번의 그림을 step_3.png로 남긴다(배경은 1배라 try에 넣어 지금 것과 견줄 수 있다)
    디벨롭: compare.png(왼쪽 시안, 오른쪽 내 그림), <확대 이름>.png, over.png(윤곽 겹침), far.png(시안과 다른 곳일수록 밝다), real.png(진짜 게임 화면에 게임 빛으로 시안과 나란히), ref.png(이 게임의 기준 그림 곁에)
    소품이면 placed.png도 낸다(맵에 띄엄띄엄 놓고 하나 앞에 주인공을 세운 것. 아래는 실눈으로 본 듯 흐린 것. 얼마나 튀는지 본다)
    탐색:   view.png(왼쪽 크게, 오른쪽 위부터 게임 빛, 까만 그림자, 흐린 명암), real.png(게임 화면). 키, 색 수, 반투명만 잰다
    배경:   laid.png(진짜 게임 화면에 깔고 주인공과 적을 세운 것. 아래는 실눈으로 본 듯 흐린 것), laid_2.png(먼 풍경의 겹만 흘러간 것), repeat.png(되풀이해 깐 것과 흐린 것. 화면보다 넓은 띠는 반을 밀어 이음새를 가운데에),
            compare.png(시안 조각과 내 그림을 같은 크기로. 내 그림은 더 넓게 보인다. 넓은 띠는 위아래로), light.png(높낮이를 적었으면. 등불을 왼쪽, 위, 오른쪽에 켠 것. 윗줄은 노멀맵 없이, 아랫줄은 노멀맵으로)
    배경이 두 곳에 깔리면 --on "뒷마당"으로 카드의 다른 자리에도 깔아 본다
python look.py <작가 폴더> pair x0 y0 x1 y1     한 자리를 크게 견준다 → pair.png
python look.py <작가 폴더> big x0 y0 x1 y1      내 그림만 게임 바닥 위에, 게임 빛을 입혀, 자 없이 → big.png
python look.py <작가 폴더> gray                 색을 뺀 명암과 실눈으로 본 듯 흐린 그림, 시안과 나란히 → gray.png
python look.py <작가 폴더> black                까만 그림자로만, 시안과 나란히 → black.png (지킬 것에 실루엣이 있으면 잴 때마다 나온다. 배경은 부를 때만, 내 그림만)
python look.py <작가 폴더> lone                 외톨이 점의 자리(강한 부위는 뺀다) → lone.png
python look.py <작가 폴더> text x0 y0 x1 y1     한 자리를 글자 격자로 적는다. 같은 색은 어느 자리에서나 같은 글자다. 글자표에는 그린 코드의 색 이름이 붙으니, 고쳐서 px.py의 grid로 그대로 다시 찍는다
python look.py <작가 폴더> try 가=a.png 나=b.png [--box x0 y0 x1 y1] [--name 눈]   여러 안을 나란히 → 눈.png(크게), 눈_game.png(게임 빛에서 몸 전체. 배경은 저마다 진짜 화면에 깐 것)
python look.py <작가 폴더> diff 옛그림.png [--box x0 y0 x1 y1]          다듬은 뒤 달라진 점을 센다. 상자 밖은 0이어야 한다. 고친 데가 여럿이면 --box를 여러 번 준다. 배경은 겹마다, 그리고 노멀맵도(비탈이 번지니 상자를 세 점 넓혀서) → diff.png

그림은 <작가 폴더>/out/pic.png를 본다. 다른 파일은 --pic으로 준다. 탐색에서는 강한 부위의 상자를 --strong x0 y0 x1 y1로 주면 외톨이 점을 셀 때 뺀다. 숫자는 틀어짐을 막는 울타리일 뿐이고, 좋고 나쁨은 그림을 열어 눈으로 정한다.
"""
import argparse, os, string, sys
sys.dont_write_bytecode = True
from numpy.fft import irfft2, rfft2
from asset import *

TOL = {'겹침': .96, '윤곽': 1.5, '자리': 4, '바닥': 3, '배율': .1, '이득': .05, '닮음': .5, '밝기': (9, 7), '물듦': 4, '키': (3, .08)}


def flat(im, bg):
    a = np.asarray(im, float); al = a[..., 3:] / 255; return a[..., :3] * al + np.array(bg, float) * (1 - al)


def bbox(m): ys, xs = np.where(m); return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else None
def fat(m): p = np.pad(m, 1); return p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
def rim(m): p = np.pad(m, 1); return m & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])


def ga(w): return w + ('이' if '가' <= w[-1] <= '힣' and (ord(w[-1]) - 0xac00) % 28 else '가')


def fit(S, L, q, R=14, soft=.7):
    """시안의 한 부위(q)를 키우고 줄이고 옮겨 가며, 그린 그림에 가장 잘 맞는 데를 찾는다. 이름표가 없어도 머리가 커졌는지 팔이 짧아졌는지 알 수 있다.
    ((맞음, 배율, dx, dy), 제자리 제 크기에서의 맞음)"""
    B = bbox(q); at = ((B[0] + B[2]) / 2, (B[1] + B[3]) / 2); M = Image.fromarray((q * 255).astype(np.uint8)); seen = {}; pl = R + int(max(B[2] - B[0], B[3] - B[1]) * .4) + 2; E = np.pad(L, ((pl, pl), (pl, pl), (0, 0)), 'edge')
    def one(k):
        k = round(k, 2)
        if k in seen: return
        x0, x1 = [int(f(at[0] + (v - at[0]) * k)) for f, v in ((np.floor, B[0]), (np.ceil, B[2]))]; y0, y1 = [int(f(at[1] + (v - at[1]) * k)) for f, v in ((np.floor, B[1]), (np.ceil, B[3]))]; g = 4; w, h = x1 - x0 + 2 * g, y1 - y0 + 2 * g
        a = np.asarray(S.warp((x0 - g, y0 - g, x1 + g, y1 + g), 3, k, at), float).reshape(h, 3, w, 3, 4); al = a[..., 3:] / 255; T = lab(blur((a[..., :3] * al + np.array(S.bg, float) * (1 - al)).mean((1, 3)), soft))[g:-g, g:-g]; w, h = w - 2 * g, h - 2 * g
        m = np.asarray(M.transform((w, h), Image.AFFINE, (1 / k, 0, (x0 - at[0]) / k + at[0], 0, 1 / k, (y0 - at[1]) / k + at[1]), Image.BILINEAR)) > 127
        W = E[y0 - R + pl:y1 + R + pl, x0 - R + pl:x1 + R + pl]; P = W.shape[:2]; n = m.sum(); t = np.where(m[..., None], T - T[m].mean(0), 0); z = np.zeros(P)
        def f(a): z[:] = 0; z[:h, :w] = a; return np.conj(rfft2(z))
        F = [rfft2(W[..., i]) for i in range(3)]; fm = f(m * 1.); c = lambda A: irfft2(A, P)[:2 * R + 1, :2 * R + 1]
        num = c(sum(F[i] * f(t[..., i]) for i in range(3))); v = c(rfft2((W ** 2).sum(-1)) * fm) - sum(c(F[i] * fm) ** 2 for i in range(3)) / n; seen[k] = num / np.sqrt((t ** 2).sum() * np.maximum(v, 1e-6) + 1e-9)
    for k in np.arange(.7, 1.61, .1): one(k)
    b = max(seen, key=lambda k: seen[k].max()); one(b - .05); one(b + .05); k = max(seen, key=lambda k: seen[k].max()); j = np.unravel_index(np.argmax(seen[k]), seen[k].shape)
    return (float(seen[k].max()), k, int(j[1]) - R, int(j[0]) - R), float(seen[1.0][R - 2:R + 3, R - 2:R + 3].max())


def groups(S):
    """비율과 색을 잴 부위 묶음. asset.json의 ratio, 없으면 큰 부위마다"""
    g = {k: [n for n in (v if isinstance(v, list) else [v]) if n in S.parts] for k, v in S.get('ratio', {}).items()}; g = {k: v for k, v in g.items() if v}
    if not g:
        for k, p in S.parts.items():
            a = np.array(p)
            if len(a) > 2 and (a.max(0) - a.min(0)).min() >= 9: g[k] = [k]
    return g


def near(S, x, y):
    b = ('', 1e9)
    for k, p in S.parts.items():
        m = S.mask(k)
        if not m.any(): continue
        ys, xs = np.where(m); d = np.hypot(xs - x, ys - y).min() + m.sum() ** .5 * .01
        if d < b[1]: b = (k, d)
    return b[0] if b[1] < 12 else '이름 없는 자리'


def hold(S, v, D, M):
    """부위가 바깥 윤곽에 닿은 몫, 그 둘레에서 윤곽이 겹치는 정도, 둘레의 넓이가 시안의 몇 배인가. 윤곽에 닿은 부위는 이것이 맞으면 크기도 맞다"""
    m = np.any([S.mask(n) for n in v], 0) & D; r = rim(m); q = fat(fat(fat(m))); bad = (M & ~fat(D)) | (D & ~fat(M))
    return (fat(fat(rim(D))) & r).sum() / max(1, r.sum()), 1 - (bad & q).sum() / max(1, (q & (D | M)).sum()), (M & q).sum() / max(1, (D & q).sum())


def strong(S):
    q = np.zeros((S.H, S.W), bool); G = S.get('ratio', {})
    for n in S.get('strong', []):
        for m in (G.get(n, [n]) if n not in S.parts else [n]):
            if m in S.parts: q |= S.mask(m)
    return q


def lone(a, M):
    """이웃 넷과 모두 다른 점, 여덟과 모두 다른 점"""
    c = a[..., 0].astype(int) * 65536 + a[..., 1].astype(int) * 256 + a[..., 2]; c = np.where(M, c, -1); p = np.pad(c, 1, constant_values=-1); H, W = c.shape; n = lambda x, y: p[1 + y:H + 1 + y, 1 + x:W + 1 + x] != c
    four = M & np.all([n(*d) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))], 0); return four, four & np.all([n(*d) for d in ((1, 1), (-1, 1), (1, -1), (-1, -1))], 0)


def lit(G, im, foot, b, z):
    """게임 화면에 세웠을 때 b(그림 속 점)가 보이는 그대로"""
    from stage import compose
    x, y = G.spot; g = compose(G, 'row', [(im, foot, (x, y))]); x, y = x - foot[0], y - foot[1]; return up(g.crop((x + b[0], y + b[1], x + b[2], y + b[3])), z)


class View:
    def __init__(s, dr, pic=None, box=None):
        s.dir = dr; s.S = Asset(dr); s.G = s.S.game; s.out = os.path.join(dr, 'look'); os.makedirs(s.out, exist_ok=True); p = pic or os.path.join(dr, 'out', 'pic.png')
        if not os.path.exists(p): sys.exit(f'{p}이 없다. 그린 그림을 거기에 두거나 --pic으로 준다')
        s.pic = p; s.im = Image.open(p).convert('RGBA'); s.free = s.S.get('track') == '탐색'
        if s.im.size != (s.S.W, s.S.H) and not s.free: sys.exit(f'크기가 {s.im.size}다. {s.S.W}x{s.S.H}으로 그린다')
        s.a = np.asarray(s.im); s.M = s.a[..., 3] > 0
        if not s.M.any(): sys.exit('빈 그림이다')
        b = bbox(s.M); s.foot = s.S.foot if s.im.size == (s.S.W, s.S.H) else [(b[0] + b[2]) // 2, b[3] - 1]; s.st = strong(s.S) if not s.free else np.zeros_like(s.M)
        if box: s.st[box[1]:box[3], box[0]:box[2]] = 1

    def on(s, bg=None):
        o = Image.new('RGBA', s.im.size, s.S.bg + (255,)) if bg is None else bg.convert('RGBA'); o.alpha_composite(s.im); return o.convert('RGB')

    def save(s, im, name): p = os.path.join(s.out, name + '.png'); im.save(p); print(p, f'{im.width}x{im.height}')

    def view(s, name):
        """한 장에서 보기: 왼쪽 크게(자 있음), 오른쪽 위부터 게임 빛, 까만 그림자, 흐린 명암"""
        from PIL import ImageFilter
        b = bbox(s.M); W, H = s.im.size; b = (max(0, b[0] - 3), max(0, b[1] - 3), min(W, b[2] + 3), min(H, b[3] + 3)); w, h = b[2] - b[0], b[3] - b[1]; z = max(2, min(22, 1060 // h, 1080 // w)); k = max(1, z // 5 * 2 if z < 10 else z // 3)
        l = grid(up(s.on().crop(b), z), b, z, 5 if z >= 14 else 10, z >= 12)
        R = [lit(s.G, s.im, s.foot, b, k), up(shade(s.M).crop(b), k), up(s.on().crop(b), k).convert('L').filter(ImageFilter.GaussianBlur(k * 1.2)).convert('RGB')]; o = Image.new('RGB', (l.width + 10 + w * k, max(l.height, h * k * 3 + 20)), (255, 255, 255)); o.paste(l, (0, 0))
        for i, t in enumerate(R): o.paste(t, (l.width + 10, i * (h * k + 10)))
        s.save(o, name)

    def pair(s, b, name, wide=1640, tall=1180, label=True):
        b = (max(0, b[0]), max(0, b[1]), min(s.S.W, b[2]), min(s.S.H, b[3])); z = max(2, min(36, (wide - 8) // 2 // (b[2] - b[0]), tall // (b[3] - b[1]))); st = 5 if z >= 14 else 10 if z >= 7 else 20
        l = grid(s.S.place(b, z), b, z, st, z >= 14, label); r = grid(up(s.on().crop(b), z), b, z, st, z >= 14, label); s.save(side(l, r), name)

    def check(s, step):
        S, a, M = s.S, s.a, s.M; bad = []; note = []; on = S.game.get('measure') or measured(S.keep); say = lambda k, m: (bad if k in on else note).append(m)   # 목록에 없는 것은 재기만 한다
        part = int(((a[..., 3] > 0) & (a[..., 3] < 255)).sum()); n = len(np.unique(a[M][:, :3], axis=0)); f4, f8 = lone(a, M); st = s.st
        if part: bad.append(f'반투명한 점 {part}개')
        if n > s.G.get('colors', 60): bad.append(f'색이 {n}가지다({s.G.get("colors", 60)}까지)')
        if s.free:
            b = bbox(M); h, want = b[3] - b[1], S.get('height'); print(f'키     {h}점 (외곽선까지. 정한 키 {want:g}), 너비 {b[2] - b[0]}점'); s.view('view')
            if abs(h - want) > max(TOL['키'][0], want * TOL['키'][1]): bad.append(f'키가 {h}점이다(정한 키 {want:g})')
            if step is not None: s.view(f'step_{step}')
        else:
            c0, al = S.small(); D = al > .5; b0, b1 = bbox(D), bbox(M); L = lab(blur(flat(s.im, S.bg), .7)); h = b0[3] - b0[1]; tight = TOL['이득'] + (.015 if h < 55 else 0); lim = TOL['겹침'] if h >= 30 else .9; T = lambda b: f'x {b[0]}~{b[2]} y {b[1]}~{b[3]} (너비÷높이 {(b[2] - b[0]) / (b[3] - b[1]):.2f})'
            print(f'키     {b1[3] - b1[1]}점 (외곽선까지), 시안 {b0[3] - b0[1]}점'); print('자리   내 그림', T(b1), ' 시안', T(b0)); out, lack = M & ~fat(D), D & ~fat(M); over = 1 - (out.sum() + lack.sum()) / (D | M).sum(); p, q = np.argwhere(rim(D)).astype(float), np.argwhere(rim(M)).astype(float); d = np.sqrt(((p[:, None] - q[None]) ** 2).sum(-1)); gap = float(np.r_[d.min(0), d.min(1)].mean())
            Q = blur((out | lack) * 1., 1.5); w = []
            for _ in range(3):
                y, x = np.unravel_index(np.argmax(Q), Q.shape)
                if Q[y, x] < .3: break
                w.append(f'({x},{y}) {near(S, x, y)} {"넘친다" if out[max(0, y - 3):y + 4, max(0, x - 3):x + 4].sum() >= lack[max(0, y - 3):y + 4, max(0, x - 3):x + 4].sum() else "모자란다"}'); Q[max(0, y - 9):y + 10, max(0, x - 9):x + 10] = 0
            print(f'윤곽   겹침 {over * 100:.0f}% (외곽선 한 점은 봐준다. {lim * 100:.0f}% 이상), 평균 {gap:.1f}점 어긋남 ({TOL["윤곽"]} 이하)' + (', 가장 다른 곳 ' + ' / '.join(w) if w else ''))
            if over < lim or gap > TOL['윤곽']: say('윤곽', '윤곽이 시안과 다르다(over.png)' + (': ' + w[0] if w else ''))
            if max(abs(x - y) for x, y in zip(b0, b1)) > max(3, min(TOL['자리'], round(h * .028))): say('윤곽', '전체 크기나 자리가 어긋났다')
            G = groups(S); inner = []; print('비율   (시안의 그 부위를 키우고 옮겨 보며 가장 잘 맞는 데를 찾은 값. 1.00배, 제자리가 맞다)')
            for k, v in G.items():
                p = np.array([q for n_ in v for q in S.parts[n_]]); q = np.zeros((S.H, S.W), bool); lo, hi = np.floor(p.min(0)).astype(int) - 3, np.ceil(p.max(0)).astype(int) + 3; q[max(0, lo[1]):hi[1], max(0, lo[0]):hi[0]] = 1; (c, kk, dx, dy), c1 = fit(S, L, q); e = ''; more = c - c1
                if more > tight and (abs(kk - 1) > TOL['배율'] + .001 or max(abs(dx), abs(dy)) > (3 if h >= 110 else 2)):
                    touch, same, area = hold(S, v, D, M)
                    if touch >= .6 and same >= lim and .9 <= area <= 1.1: more = 0; e = '<- 크기는 맞다(그 자리의 윤곽이 겹친다). 외곽선이나 명암이 시안과 달라 닮음만 낮다'
                    elif touch < .2 and c < .55: more = 0; inner.append(k); e = '<- 몸 안쪽이라 크기를 못 쟀다. 명암이 시안과 다르니 눈으로 견준다'
                    else: e = f'<- 시안보다 {"크다" if kk > 1.1 else "작다" if kk < .9 else "옮겨졌다"}'; say('비율', f'{k}: 시안의 {kk:.2f}배, ({dx:+d},{dy:+d})만큼 옮겨졌다')
                elif c1 < TOL['닮음']: e = '<- 모양이나 색이 시안과 다르다'
                m = np.any([S.mask(n_) for n_ in v], 0) & M & D; t = ''
                if m.any():
                    u = lab(flat(s.im, S.bg))[m].mean(0) - lab(c0)[m].mean(0); t = f'밝기 {u[0]:+.0f}'
                    if u[0] > TOL['밝기'][1] or u[0] < -TOL['밝기'][0]: t += f' <- 시안보다 {"밝다" if u[0] > 0 else "어둡다"}'; say('색', f'{ga(k)} 시안보다 {"밝다" if u[0] > 0 else "어둡다"}')
                    if np.hypot(u[1], u[2]) > TOL['물듦']: t += ' <- 색이 물들었다'; say('색', f'{k}의 색이 시안과 다르다')
                z = more > .02; print(f'  {k}: {kk if z else 1:.2f}배 ({dx if z else 0:+d},{dy if z else 0:+d})  닮음 {c1:.2f}  {t}  {e}')
            for k, (x0, x1, y) in S.get('ground', {}).items():
                q = np.where(M[max(0, y - 14):y + 12, x0:x1].any(1))[0]; v = int(q.max()) + 1 + max(0, y - 14) if len(q) else None
                if v is None or abs(v - y) > TOL['바닥']: bad.append(f'{k}: 바닥에 닿는 높이 {v}(시안 {y})')
            E = np.sqrt(((lab(blur(flat(s.im, S.bg), 2.4)) - lab(blur(c0, 2.4))) ** 2).sum(-1)) * (D | M); Q = E.copy(); far = []
            for _ in range(5):
                y, x = np.unravel_index(np.argmax(Q), Q.shape)
                if Q[y, x] < 6: break
                far.append(f'({x},{y}) {near(S, x, y)} {Q[y, x]:.0f}'); Q[max(0, y - 9):y + 10, max(0, x - 9):x + 10] = 0
            print('시안과 가장 다른 곳  ' + (' / '.join(far) or '눈에 띄는 데 없음')); h = np.clip(E * 9, 0, 255).astype(np.uint8); s.save(up(Image.fromarray(np.dstack([h, h // 2 + 12, 40 + h // 5])), 5), 'far')
            o = np.full((S.H, S.W, 3), S.bg, np.uint8); o[D & M] = (120, 124, 140); o[M & ~D] = (240, 80, 80); o[D & ~M] = (80, 150, 255); s.save(up(Image.fromarray(o), 5), 'over')
            b = (min(b0[0], b1[0]) - 4, min(b0[1], b1[1]) - 4, max(b0[2], b1[2]) + 4, max(b0[3], b1[3]) + 4); s.pair(b, 'compare')
            if step is not None: s.pair(b, f'step_{step}')
            for k, b in S.get('zooms', {}).items(): s.pair(tuple(b), k)
        weak = M & ~st; print(f'점     색 {n}가지, 강한 부위 밖의 외톨이 점: 이웃 넷과 다른 점 {(f4 & weak).sum() / max(1, weak.sum()) * 100:.1f}%, 여덟과도 다른 점 {int((f8 & weak).sum())}개')
        s.real(); s.ref()
        if S.prop: s.placed()
        if not s.free and any(q in k for k in s.S.keep for q in ('실루엣', '윤곽')): s.black()
        if note: print('참고(이 그림의 지킬 것에 없어서 어긴 것으로 세지 않는다): ' + ' / '.join(note))
        eye = [k for k in S.keep if not measured([k])] + ([] if s.free else inner)
        if not s.free and eye: print('눈으로 볼 것: ' + ', '.join(eye))
        print('고칠 것: ' + ' / '.join(bad) if bad else '통과' + (' (키, 색 수, 반투명만 봤다. 의도가 보이는지는 real.png를 눈으로 보고 정한다)' if s.free else ''))

    def real(s):
        """게임 화면에서 본 그대로. 디벨롭은 왼쪽에 시안을 같은 빛, 같은 크기로 함께 세운다"""
        from stage import compose, concept_on
        G = s.G; at, y = G.spot; W, H = G.W, min(G.H, y + 58); z = max(2, round(G.zoom * .75))
        if s.free: s.save(up(compose(G, 'row', [(s.im, s.foot, (at, y))]).crop((max(0, at - round(W * .255)), 0, min(W, at + round(W * .412)), H)), z), 'real'); return
        w = bbox(s.M)[2] - bbox(s.M)[0]; d = min((w + 24) // 2, G.w // 2 - 5 - w // 2); e = d + w // 2 + 5; m = min(max(at, e), W - e) if s.S.get('spots') else G.mid; g = up(compose(G, 'row', [(s.im, s.foot, (m + d, y))], at), z); s.save(concept_on(g, s.S, 'row', (m - d, y), z, at).crop((max(0, m - d - w // 2 - 16) * z, 0, min(W, m + d + w // 2 + 16) * z, H * z)), 'real')

    def ref(s):
        """이 게임의 확정된 그림 곁에 세워 화풍이 같은지 본다 (왼쪽 기준 그림, 오른쪽 내 그림)"""
        from stage import beside, lineup
        g = beside(s.G, [('', s.im, s.foot)], s.S.get('height', 60), label=False, kind=s.S.get('kind'))
        if s.G.refs() and not g: print('기준 그림 곁에 세울 자리가 좁다. game-card/theme.png를 열어 견준다')
        for g in g: s.save(up(lineup(s.G, g[:2], light=s.G.at, label=False)[0], max(2, round(s.G.zoom * .75))), 'ref')

    def placed(s):
        """맵에 놓고 주인공을 앞에 세운 모습. 아래는 색을 살린 채 흐린 것: 눈이 어디로 먼저 가는지 본다"""
        from PIL import ImageFilter; from stage import placed
        p = s.S.get('spots'); ys = [y for _, y in p or []] + [s.G.y]; z = max(2, round(s.G.zoom * .75)); g = up(placed(s.G, s.im, s.foot, spots=p), z); y = max(0, min(ys) - max(s.foot[1], s.G.hero) - round(s.G.H * .12)) * z; g = g.crop((0, y, g.width, min(g.height, (max(ys) + round(s.G.H * .13)) * z))); o = Image.new('RGB', (g.width, g.height * 2 + 8), (255, 255, 255)); o.paste(g, (0, 0)); o.paste(g.filter(ImageFilter.GaussianBlur(z * 3)), (0, g.height + 8)); s.save(o, 'placed')

    def big(s, b):
        z = max(2, min(24, 1500 // (b[2] - b[0]), 1200 // (b[3] - b[1])))
        if s.S.back: import lay; s.save(lay.sample(s.S, s.im.crop(b), b[2] - b[0], b[3] - b[1], z), 'big'); return
        s.save(lit(s.G, s.im, s.foot, b, z), 'big')

    def gray(s):
        S = s.S; b = (0, 0, S.W, S.H); z = max(2, 800 // S.W); from PIL import ImageFilter; r = up(s.on(), z); ims = [r] if s.free else [S.place(b, z), r]
        a, c = side(*[i.convert('L').convert('RGB') for i in ims]), side(*[i.filter(ImageFilter.GaussianBlur(z * 3)) for i in ims]); o = Image.new('RGB', (a.width, a.height * 2 + 8), (255, 255, 255)); o.paste(a, (0, 0)); o.paste(c, (0, a.height + 8)); s.save(o, 'gray')

    def black(s):
        """까만 그림자로만. 디벨롭은 왼쪽 시안, 오른쪽 내 그림"""
        z = max(2, 760 // s.im.width); r = up(shade(s.M), z); s.save(r if s.free or s.S.back else side(up(shade(s.S.small()[1] > .5), z), r), 'black')

    def lone(s):
        f4, f8 = lone(s.a, s.M); st = s.st; w8 = f8 & ~st; G = {}
        for y, x in np.argwhere(w8): G.setdefault(near(s.S, x, y) if s.S.parts else '점', []).append((int(x), int(y)))
        for k, v in sorted(G.items(), key=lambda t: -len(t[1])): print(f'{k} {len(v)}:', *([] if s.S.back else v))   # 배경은 두 색을 섞는 점무늬까지 세므로 수만 적는다
        if not G: print('여덟 이웃과 모두 다른 점이 없다')
        o = (np.asarray(s.on()) * .55).astype(np.uint8); o[f4 & ~st] = (255, 200, 0); o[w8] = (255, 0, 60); s.save(up(Image.fromarray(o), max(3, 1200 // s.im.width)), 'lone')

    def text(s, b):
        x0, y0, x1, y1 = b; c = s.a[y0:y1, x0:x1]; u = {}
        for r in c:
            for p in r:
                if p[3]: u.setdefault(tuple(int(v) for v in p[:3]), 0); u[tuple(int(v) for v in p[:3])] += 1
        T = string.ascii_lowercase + string.ascii_uppercase + string.digits; L = sorted({tuple(c_) for c_ in s.a[s.a[..., 3] > 0][:, :3].tolist()}, key=lambda c_: (lum(c_), c_)); L = L if len(L) <= len(T) else sorted(u, key=lum)   # 온 그림의 색에 글자를 매긴다
        if len(L) > len(T): sys.exit(f'색이 {len(L)}가지다. 상자를 줄인다')
        N = dict(zip(L, T)); f = os.path.splitext(s.pic)[0] + '.pal.json'; pal = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}; h = {c_: '#%02x%02x%02x' % c_ for c_ in N}
        print('글자표 (어두운 색부터):', '{' + ', '.join(f"'{t}': '{pal.get(h[c_], h[c_])}'" for c_, t in N.items() if c_ in u) + '}'); print('     ' + ''.join(str(x // 10 % 10) if x % 10 == 0 else ' ' for x in range(x0, x1))); print('     ' + ''.join(str(x % 10) for x in range(x0, x1)))
        for j, r in enumerate(c): print(f'{y0 + j:4d} ' + ''.join(N[tuple(int(v) for v in p[:3])] if p[3] else '.' for p in r))

    def near(s, b):
        """되풀이되는 바닥과 벽은 시안 조각이 한 장보다 작다. 조각 밖의 자리를 짚으면 조각 안의 가장 가까운 데를 곁에 놓는다"""
        if not s.S.get('wrap'): return b
        import lay
        e = lay.crop(s.S, 9999, 9999); x, y = (max(e[i], min(b[i], e[i + 2] - (b[i + 2] - b[i]))) for i in (0, 1)); return [x, y, x + b[2] - b[0], y + b[3] - b[1]]

    def tries(s, items, b, name):
        box = b; c = bbox(s.M); c = [c[0] - 6, c[1] - 6, c[2] + 6, c[3] + 6]; b = b or [max(0, c[0]), max(0, c[1]), min(s.S.W, c[2]), min(s.S.H, c[3])]; L = [(k, Image.open(p).convert('RGBA')) for k, p in items]; n = len(items) + (not s.free); tall = s.S.back and b[2] - b[0] > 2 * (b[3] - b[1]); z = max(1, min(8, 1500 // (b[2] - b[0]), 1600 // n // (b[3] - b[1]))) if tall else max(2, min(20, (1640 - 8 * n) // n // (b[2] - b[0]), 900 // (b[3] - b[1]))); from stage import names, tag; o = [] if s.free else [('시안', s.S.place(s.near(b), z))]
        for k, i in L: t = Image.new('RGBA', i.size, s.S.bg + (255,)); t.alpha_composite(i); o.append((k, up(t.convert('RGB').crop(b), z)))
        N = names([k for k, _ in L])
        def cap(k, i): q = Image.new('RGB', (i.width, i.height + 38), (24, 22, 34)); q.paste(i, (0, 38)); tag(q, N.get(k, k), i.width / 2, 1, 1, 2); return q   # 이름은 그림 위에 따로. 그림을 가리지 않게
        if s.S.back: import lay
        s.save((lay.over if tall else side)(*[cap(k, i) for k, i in o]), name)   # 넓은 띠는 위아래로
        if s.S.back: s.save(lay.tries(s.S, items, box), name + '_game'); return
        q = max(2, min(5, (1640 - 8 * len(L)) // len(L) // (c[2] - c[0]))); s.save(side(*[lit(s.G, i, s.foot, c, q) for _, i in L]), name + '_game')

    def diff(s, old, B):
        p = np.asarray(Image.open(old).convert('RGBA')); q = (p != s.a).any(-1) & (s.M | (p[..., 3] > 0)); new = {tuple(c) for c in s.a[s.M][:, :3].tolist()} - {tuple(c) for c in p[p[..., 3] > 0][:, :3].tolist()}; i = np.zeros_like(q); j = i.copy(); B = B or []; b = [f(v) for f, v in zip((min, min, max, max), zip(*B))]
        for x0, y0, x1, y1 in B: i[y0:y1, x0:x1] = 1; j[max(0, y0 - 3):y1 + 3, max(0, x0 - 3):x1 + 3] = 1
        print(f'달라진 점 {int(q.sum())}개' + (f', 상자 안 {int((q & i).sum())}개, 밖 {int((q & ~i).sum())}개' if b else '') + f', 새로 생긴 색 {len(new)}가지')
        if b and (q & ~i).any(): print('<- 고치기로 한 자리 밖이 달라졌다:', bbox(q & ~i))
        for n in [*s.S.get('layers', []), 'pic_normal'] if s.S.back else ():   # 겹은 앞 겹에 가린 데까지, 노멀맵은 색과 따로 견준다
            u, v = (os.path.join(os.path.dirname(t) or '.', n + '.png') for t in (old, s.pic))
            if os.path.exists(u) and os.path.exists(v): t = (np.asarray(Image.open(u).convert('RGBA')) != np.asarray(Image.open(v).convert('RGBA'))).any(-1); print(f'  {"노멀맵" if n == "pic_normal" else n}: 달라진 점 {int(t.sum())}개' + (f', 상자 밖 {int((t & ~(j if n == "pic_normal" else i)).sum())}개' if b else ''))
        if q.any():
            c = b or [v + e for v, e in zip(bbox(q), (-6, -6, 6, 6))]; c = [max(0, c[0]), max(0, c[1]), min(s.S.W, c[2]), min(s.S.H, c[3])]; z = max(2, min(20, 800 // (c[2] - c[0]), 1100 // (c[3] - c[1]))); f = s.G.patch(*s.im.size).convert('RGBA'); g = f.copy(); g.alpha_composite(Image.fromarray(p)); s.save(side(up(g.convert('RGB').crop(c), z), up(s.on(f).crop(c), z)), 'diff')


if __name__ == '__main__':
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument('dir'); P.add_argument('cmd', nargs='?', default='check'); P.add_argument('rest', nargs='*'); P.add_argument('--pic'); P.add_argument('--step'); P.add_argument('--on'); P.add_argument('--box', type=int, nargs=4, action='append'); P.add_argument('--name', default='try'); P.add_argument('--strong', type=int, nargs=4); a = P.parse_args(); v = View(a.dir, a.pic, a.strong); b = [int(t) for t in a.rest] if a.cmd in ('pair', 'big', 'text') else None
    if b is not None and len(b) != 4: sys.exit('자리 넷(x0 y0 x1 y1)을 준다')
    if a.on: import lay; lay.move(v.S, a.on)
    if a.cmd == 'check' and v.S.back: import lay; lay.check(v, a.step)
    elif a.cmd == 'check': v.check(a.step)
    elif a.cmd == 'pair': v.pair(b, 'pair')
    elif a.cmd == 'big': v.big(b)
    elif a.cmd == 'gray': v.gray()
    elif a.cmd == 'black': v.black()
    elif a.cmd == 'lone': v.lone()
    elif a.cmd == 'text': v.text(b)
    elif a.cmd == 'try': v.tries([t.split('=', 1) for t in a.rest], a.box and a.box[0], a.name)
    elif a.cmd == 'diff': v.diff(a.rest[0], a.box)
    else: sys.exit(__doc__)
