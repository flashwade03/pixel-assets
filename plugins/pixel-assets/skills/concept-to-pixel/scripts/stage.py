#!/usr/bin/env python3
"""그림을 진짜 게임 화면에 세워, 기기에서 보이는 크기로 찍는다. 고르는 사람에게는 이 그림을 먼저 보여 준다.

python stage.py <작업 폴더> 가=a/out/pic.png 나=b/out/pic.png …   [--blind] [--no-concept] [--flat] [--out show/다듬기]
    show/나란히.png      셋까지 한 화면에 (넷부터는 나란히_2.png)
    show/시안과_가.png   같은 자리, 같은 크기로 왼쪽 시안, 오른쪽 그림. 탐색은 시안과.png 한 장에 시안과 모두를 함께 세운다
    show/기준과.png      이 게임에서 이미 확정한 그림 곁에. 같은 게임의 그림으로 보이는지 본다 (카드에 기준 그림이 있을 때)
    show/놓은_가.png     소품이면 싸움과 떼 대신 이것이 나온다. 맵에 띄엄띄엄 셋까지 놓고 하나 앞에 주인공을 세운다(game.py hero로 넣은 그림, 없으면 잿빛 그림자)
                         놓일 자리를 정해 두었으면(prep.py new --at) 나란히와 이 그림은 그 자리에 놓는다
    show/싸움_가.png     싸우는 화면에 하나씩. 작은 적은 떼_가.png(여럿이 주인공을 둘러싼 화면)가 대신 나온다. 게임 카드에 그 화면이 없으면 건너뛴다
    카드의 rotate가 true면 싸움과 떼를 휴대폰을 옆으로 돌려 보라고 눕혀 놓는다 (--flat이면 눕히지 않는다)
    --blind는 순서를 섞어 가, 나, 다 …로 이름 붙이고 짝을 show/key.json에만 적는다. 다시 찍어도 한번 붙인 이름은 바뀌지 않는다
python stage.py <작업 폴더> a=a/out/pic.png b=b/out/pic.png … --judge
    사정을 모르는 심사자에게 줄 그림. 하나씩 따로 세워, 뜻 없는 폴더에 1.png, 2.png …로 낸다. 디벨롭은 시안도 섞는다. 기준 그림이 있으면
    그것과 섞어 번호만 붙인 함께.png도 낸다(다른 게임에서 온 것 같은 그림이 있는지 묻는 그림). 지킬 것에 실루엣이 있으면 까만 1_그림자.png도 낸다. 짝은 show/judge_key.json에만 적는다
    배경(바닥, 벽, 먼 풍경)이면 위의 것들 대신 이것이 나온다: 깐_가.png(진짜 게임 화면에 깐 것), 깐_가_옮긴.png(먼 풍경의 겹이 서로 다르게 흘러간 것), 깐_지금.png(지금 게임의 그 자리),
    시안과_가.png(같은 크기의 시안 조각과 나란히. 넓은 띠는 위아래로), 빛_가.png(노멀맵이 있으면. 등불 하나를 켜고 위는 노멀맵 없이, 아래는 노멀맵으로). 다른 자리에도 깔아 보려면 --on "뒷마당" --out show/뒷마당
python stage.py <그림 폴더> 석등=석등/석등.png 비석=비석/비석.png … --set
    작업 폴더가 서로 다른 그림을 저마다의 발밑으로 한 줄에 세운다 → show/한벌.png (자리가 모자라면 한벌_2.png). 크기와 빛과 화풍이 한 벌로 보이는지 본다
    배경이 섞여 있으면 그것부터 화면에 깔고 나머지를 그 위에 세운다

화면, 빛, 설 자리는 게임 카드(game-card/)에서 온다. 게임이 바뀌면 카드의 그림을 새로 뜬다(references/game.md).
"""
import argparse, json, os, random, sys, tempfile
sys.dont_write_bytecode = True
from asset import *

class Letters(dict):
    """이름표 글자(Galmuri14에서 뜬 점 모양. assets/labels-LICENSE.txt). 쓸 때 푼다"""
    def __getitem__(s, c):
        v = dict.__getitem__(s, c)
        if isinstance(v, str): w, x, y, n, *h = v.split(' '); h = ''.join(h); n = int(n); q = (n + 3) // 4; v = s[c] = {'w': int(w), 'x': int(x), 'y': int(y), 'r': [format(int(h[i:i + q], 16), f'0{q * 4}b')[:n] for i in range(0, len(h), q)]}
        return v


_L = Letters(json.load(open(os.path.join(ART, 'labels.json'), encoding='utf-8'))['칸'])


def ellipse(shape, x, y, a, b, z=1):
    gy, gx = np.mgrid[0:shape[0], 0:shape[1]]; return (((gx + .5) / z - x) / a) ** 2 + (((gy + .5) / z - y) / b) ** 2 <= 1


def touch(al, foot):
    """땅에 닿은 자리: (가운데 x, 바닥 y, 반너비). 발밑 기준"""
    H, W = al.shape; b = np.where(al.any(0), H - 1 - np.argmax(al[::-1], 0), -1); o = []; r = None
    for x in range(W + 1):
        y = b[x] if x < W else -1
        if y >= foot[1] - 7: r = [x, x, y] if r is None else [r[0], x, max(r[2], y)]
        elif r:
            if r[1] - r[0] > 5: o.append(((r[0] + r[1]) / 2 - foot[0], r[2] - foot[1], (r[1] - r[0]) / 2 + 3))
            r = None
    return o


def patch(M, A, s, d):
    """자리 s의 빛. d만큼 옆자리의 것을 가져온다"""
    x = np.clip(np.arange(s[1].start, s[1].stop) + d, 0, M.shape[1] - 1); return M[s[0]][:, x], A[s[0]][:, x]


def compose(G, name, items, light=None):
    """items: [(그림, 그림 속 발밑, 마당의 자리)]. 게임의 빛과 그림자를 그대로 얹는다. light를 주면 어디에 서도 그 x의 빛을 받는다(견줄 때 주인공 가까이 선 그림만 밝아지지 않게)"""
    E, M, A = G.scene(name); out = E.copy(); sh = A + M * np.array([10, 10, 20.]); v, d = G.get('tilt', .2), G.get('shadow', 1)   # v: 바닥에 놓인 원이 얼마나 납작한가, d: 그림자의 세기
    for im, foot, (px, py) in sorted(items, key=lambda t: t[2][1]):
        a = np.asarray(im.convert('RGBA'), float); al = a[..., 3] > 127; xs = np.where(al.any(0))[0]; hw = (xs.max() + 1 - xs.min()) / 2; cx = px + (xs.max() + 1 + xs.min()) / 2 - foot[0]
        for f in (1, .92, .82, .7): q = ellipse(E.shape[:2], cx + 2, py - 1, hw * f, hw * f * v)[..., None]; out = np.where(q, out * (1 - .13 * d) + sh * .13 * d, out)
        for x, y, r in touch(al, foot): q = ellipse(E.shape[:2], px + x, py + y, r, 22.5 * v)[..., None]; out = np.where(q, out * (1 - .3 * d) + sh * .3 * d, out)
        h, w = al.shape; x0, y0 = px - foot[0], py - foot[1]; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(E.shape[1], x0 + w), min(E.shape[0], y0 + h); s = (slice(Y0, Y1), slice(X0, X1)); c = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, :3]; m, p = patch(M, A, s, 0 if light is None else light - px)
        out[s] = np.where(al[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None], p + m * c, out[s])
    return Image.fromarray(np.clip(out + .5, 0, 255).astype(np.uint8))


def concept_on(big, S, name, at, z, light=None):
    """시안을 줄이되 점으로 깨지 않고, 같은 자리와 크기와 빛으로 얹는다"""
    E, M, A = S.game.scene(name); x0, y0 = at[0] - S.foot[0], at[1] - S.foot[1]; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(E.shape[1], x0 + S.W), min(E.shape[0], y0 + S.H); c = np.asarray(S.warp((X0 - x0, Y0 - y0, X1 - x0, Y1 - y0), z), float); k = c[..., 3:] / 255
    s = (slice(Y0, Y1), slice(X0, X1)); m, a = [v.repeat(z, 0).repeat(z, 1) for v in patch(M, A, s, 0 if light is None else light - at[0])]; b = np.asarray(big, float).copy(); q = (slice(Y0 * z, Y1 * z), slice(X0 * z, X1 * z)); b[q] = b[q] * (1 - k) + (a + m * c[..., :3]) * k; return Image.fromarray(b.astype(np.uint8))


def slot(G, k, im, label=True):
    """한 줄로 세울 때 차지하는 너비. 몸이 좁고 이름이 길면 이름표의 너비다(이름표끼리 겹치지 않게). label에 글자를 주면 그 글자의 너비로 본다"""
    b = im.getbbox(); return max(b[2] - b[0], sum(_L[c]['w'] if c in _L else 6 for c in (label if isinstance(label, str) else k)) * G.k - 6 if label else 0)


def fits(G, items, gap=12, label=True):
    """앞에서부터 몇 개가 한 줄에 서는가"""
    w = [slot(G, k, i, label) for k, i, *_ in items]; n = len(w)
    while n > 1 and sum(w[:n]) + gap * (n + 1) > G.w: n -= 1
    return n


def lineup(G, items, gap=12, light=None, label=True):
    """(이름, 그림, 발밑)을 왼쪽부터 너비대로 한 줄로 세운다. 자리가 모자라면 뒤에서부터 뺀다. (1배 화면, [(이름, x)])"""
    L = [(k, i, f, i.getbbox(), slot(G, k, i, label)) for k, i, f in items[:fits(G, items, gap, label)]]
    x = G.mid - (sum(w for *_, w in L) + gap * (len(L) - 1)) // 2; P = []
    for k, i, f, b, w in L: u = x + (w - b[2] + b[0]) // 2; P.append((k, i, f, u - b[0] + f[0], u + (b[2] - b[0]) // 2)); x += w + gap
    return compose(G, 'row', [(i, f, (px, G.y)) for _, i, f, px, _ in P], light), [(k, c) for k, *_, c in P]


def beside(G, items, height, gap=12, label=True, kind=None):
    """기준 그림 곁에 세울 묶음들. 갈래(소품인가 아닌가)가 같고 키가 비슷한 기준 그림을 맨 앞에 두고, 자리가 남으면 하나를 더 끝에 세운다. 그림이 많으면 여러 묶음으로 나눈다"""
    wd = lambda t: slot(G, t[0], t[1], label); need = lambda L: sum(wd(t) for t in L) + gap * (len(L) + 1); big = max(wd(t) for t in items); P = []
    R = [r for r in [r[:3] for r in sorted(G.refs(), key=lambda r: (r[3].get('kind') != kind, abs(r[1].height - height)))] if wd(r) + big + gap * 3 <= G.w]
    for t in items if R else []:
        if P and need(R[:1] + P[-1] + [t]) <= G.w: P[-1].append(t)
        else: P.append([t])
    return [R[:1] + p + (R[1:2] if need(R[:2] + p) <= G.w else []) for p in P]


def placed(G, im, foot, wide=0, spots=None):
    """소품을 맵에 놓은 모습. 같은 것을 셋까지 사이를 달리해 놓고 하나 앞에 주인공을 세운다. 내려다보는 게임이면 앞뒤로도 어긋나게 놓는다. 여럿을 견줄 때는 가장 넓은 것의 너비(wide)를 주어 놓는 수를 맞춘다.
    놓일 자리(spots)가 정해져 있으면 거기 놓고, 주인공은 제가 서는 줄에서 첫 자리 곁에 선다"""
    b = im.getbbox(); w = max(wide, b[2] - b[0])
    if spots: (man, at), x = G.body(), spots[0][0]; h = man.width / 2; x += (w / 2 + h + 6) * (1 if x < G.mid else -1); return compose(G, 'row', [(im, foot, p) for p in spots] + [(man, at, (round(min(max(x, G.x0 + h), G.x1 - h)), G.y))])
    n = 3 if w * 4 < G.w else 2 if w * 2.6 < G.w else 1; X, Y = {3: ((.15, .5, .87), (-.1, 0, .06)), 2: ((.24, .72), (-.06, 0)), 1: ((.46,), (0,))}[n]; top = G.get('tilt', .2) > .12; man, at = G.body()
    P = [(im, foot, (round(G.x0 + G.w * x), G.y + round(G.H * y) * top)) for x, y in zip(X, Y)]; x, y = P[n // 2][2]; return compose(G, 'row', P + [(man, at, (round(x + (b[0] + b[2]) / 2 - foot[0] + w * .1) + at[0], y + 5 * top))])   # 소품의 오른쪽을 조금 가리고 선다


def together(G, T, out):
    """작업 폴더가 서로 다른 그림을 저마다의 발밑으로 한 줄에. 자리가 모자라면 다음 장으로 넘긴다"""
    L = []; B = []
    for k, p in T:
        im = Image.open(p).convert('RGBA'); d = climb(os.path.dirname(os.path.abspath(p)), lambda q: q if os.path.exists(os.path.join(q, 'asset.json')) else None); S = Asset(d) if d else None
        if S and S.back: B.append((S, p)); continue
        L.append((k, im, S.foot if S and im.size == (S.W, S.H) else sole(im)))
    if B:
        import lay; g = lay.screen(G, B)
        if not L: up(lay.stand(B[0][0], g), G.zoom).save(os.path.join(out, '한벌.png')); print(os.path.join(out, '한벌.png')); return
        G._s['row'] = (g, *G.scene('row')[1:])
    N = names([k for k, *_ in L]); L = [(N[k], i, f) for k, i, f in L]; n = 0
    def pages(k):
        G.k = k; q = L; c = 0
        while q: q = q[fits(G, q):]; c += 1
        return c
    G.k = min(range(G.k, 0, -1), key=pages)   # 크기를 견주려면 한 장에 다 서야 한다. 이름표가 자리를 먹으면 이름표를 줄인다
    while L: n += 1; g, xs = lineup(G, L); g = up(g, G.zoom); [tag(g, k, x, G.name_y, G.zoom, G.k) for k, x in xs]; g.save(os.path.join(out, '한벌' + (f'_{n}' if n > 1 else '') + '.png')); L = L[len(xs):]
    print(out, '에', ', '.join(f'한벌{f"_{i}" if i > 1 else ""}.png' for i in range(1, n + 1)))


def names(ks):
    """그림에 적을 이름표. 찍을 수 없는 글자가 섞였으면 모두 가, 나, 다로 바꾸고 짝을 찍어 준다"""
    ok = all(c in _L or c == ' ' for k in ks for c in k); o = dict(zip(ks, ks if ok else '가나다라마바사아자차카타파하'))
    if not ok: print('그림의 이름표:', ', '.join(f'{v} = {k}' for k, v in o.items()))
    return o


def tag(im, text, x, y, z, k=2):
    """점 글꼴로 이름표. (x, y)는 화면의 자리, 글자는 k배. 긴 이름이 화면 밖으로 잘리면 안으로 민다"""
    d = ImageDraw.Draw(im); g = [_L[c] if c in _L else {'w': 6, 'x': 0, 'y': 0, 'r': []} for c in text]; w = sum(c['w'] for c in g) * k; x = max(w / 2 + k, min(im.width / z - w / 2 - k, x)); px = [(x - w / 2 + (sum(t['w'] for t in g[:i]) + c['x'] + a) * k, y + (c['y'] + b) * k) for i, c in enumerate(g) for b, r in enumerate(c['r']) for a, v in enumerate(r) if v == '1']
    for grow, col in ((1, (5, 6, 13)), (0, (246, 230, 184))):
        for a, b in px: d.rectangle(((a - grow) * z, (b - grow) * z, (a + k + grow) * z - 1, (b + k + grow) * z - 1), fill=col)


def main():
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument('dir'); P.add_argument('pics', nargs='+'); P.add_argument('--blind', action='store_true'); P.add_argument('--judge', action='store_true'); P.add_argument('--flat', action='store_true'); P.add_argument('--no-concept', action='store_true'); P.add_argument('--set', action='store_true'); P.add_argument('--out', default='show'); P.add_argument('--on'); a = P.parse_args()
    if a.set: out = os.path.join(a.dir, a.out); os.makedirs(out, exist_ok=True); return together(Game(a.dir), [(k, found(a.dir, p)) for k, p in (q.split('=', 1) for q in a.pics)], out)
    S = Asset(a.dir); G = S.game; out = os.path.join(S.dir, a.out); os.makedirs(out, exist_ok=True); T = [p.split('=', 1) for p in a.pics]; path = lambda p: found(S.dir, p)
    if a.blind:
        f = os.path.join(out, 'key.json'); K = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}; had = {p: k for k, p in K.items()}; new = [p for _, p in T if p not in had]; random.SystemRandom().shuffle(new); left = [c for c in '가나다라마바사아' if c not in K]
        for c, p in zip(left, new): K[c] = p; had[p] = c
        T = sorted([had[p], p] for _, p in T); json.dump(K, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L = [(k, Image.open(path(p)).convert('RGBA')) for k, p in T]; N = names([k for k, _ in L])
    if S.back: import lay; a.on and lay.move(S, a.on); return lay.show(S, T, L, N, out, a.judge, not a.no_concept)
    Z, W, H, tk = G.zoom, G.W, G.H, G.k; con = not a.no_concept; free = S.get('track') == '탐색'; row, at, name = G.y, G.at, G.name_y; mid, w = G.mid, G.w; q = lambda f: round(w * f); spots = S.get('spots') if S.prop else None; under = lambda p: (p[0], min(p[1] + 6, H - 19 * tk))   # q: 그림이 설 자리 너비의 몇 할, under: 놓인 것 바로 아래 이름표 자리
    foot = lambda im: S.foot if im.size == (S.W, S.H) else ((im.getbbox()[0] + im.getbbox()[2]) // 2, im.getbbox()[3] - 1); wide = max(im.getbbox()[2] - im.getbbox()[0] for _, im in L); per = max(1, min(3, w // max(q(.294), wide + 4))); step = min(max(q(.304), wide + 10), w // per)
    if a.judge:
        J = [(p, im) for (_, p), (_, im) in zip(T, L)] + ([('시안', None)] if con and not free else []); random.SystemRandom().shuffle(J); d = tempfile.mkdtemp(); hw = min(q(.284), wide // 2 + 30); top = max([S.foot[1] if im is None else foot(im)[1] - im.getbbox()[1] for _, im in J]) + 24
        dark = any(q in k for k in S.keep for q in ('실루엣', '윤곽')); x, y = G.spot
        for i, (p, im) in enumerate(J, 1):
            if dark: up(shade(S.small()[1] > .5 if im is None else np.asarray(im)[..., 3] > 127), Z).save(os.path.join(d, f'{i}_그림자.png'))
            g = concept_on(up(compose(G, 'row', [], x), Z), S, 'row', (x, y), Z, x) if im is None else up(compose(G, 'row', [(im, foot(im), (x, y))], x), Z); g.crop((max(0, x - hw) * Z, max(0, y - top) * Z, min(W, x + hw) * Z, min(H, y + 28) * Z)).save(os.path.join(d, f'{i}.png'))
        K = {str(i): p for i, (p, _) in enumerate(J, 1)}
        for n, g in enumerate(beside(G, [(p, im, foot(im)) for (_, p), (_, im) in zip(T, L)], S.get('height', 60), label='00', kind=S.get('kind')), 1):   # 기준 그림과 섞어 번호만 붙인다. 화풍이 다른 것이 있는지 묻는다
            random.SystemRandom().shuffle(g); q = '함께' + (f'_{n}' if n > 1 else ''); K[q] = [k for k, *_ in g]; im, xs = lineup(G, g, light=at, label='00'); im = up(im, Z); [tag(im, str(i), x, name, Z, tk) for i, (_, x) in enumerate(xs, 1)]; im.save(os.path.join(d, q + '.png'))
        json.dump(K, open(os.path.join(out, 'judge_key.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(d, '에', ', '.join(f'{k}.png' for k in K), '(짝은 judge_key.json. 답을 받은 뒤에 연다)'); return
    if spots: per = min(per, len(spots))
    for n in range(0, len(L), per):
        g = L[n:n + per]; ps = spots[:len(g)] if spots else [(round(mid + (i - (len(g) - 1) / 2) * step), row) for i in range(len(g))]; im = up(compose(G, 'row', [(p, foot(p), o) for (k, p), o in zip(g, ps)], ps[0][0] if spots else at), Z)
        for (k, _), o in zip(g, ps): tag(im, N[k], *(under(o) if spots else (o[0], name)), Z, tk)
        im.save(os.path.join(out, '나란히' + (f'_{n // per + 1}' if n else '') + '.png'))
    n = min(3, len(L)); gapx = w // (n + 1); one = free and con and wide + 6 <= gapx
    if one:   # 탐색: 시안과 모두를 한 장에
        xs = [round(mid + (i - n / 2) * min(q(.294), gapx)) for i in range(n + 1)]; im = concept_on(up(compose(G, 'row', [(p, foot(p), (x, row)) for (k, p), x in zip(L, xs[1:])], at), Z), S, 'row', (xs[0], row), Z, at)
        for k, x in zip(['시안'] + [N[k] for k, _ in L], xs): tag(im, k, x, name, Z, tk)
        im.save(os.path.join(out, '시안과.png'))
    for n, g in enumerate(beside(G, [(N[k], p, foot(p)) for k, p in L], S.get('height', 60), kind=S.get('kind')), 1):   # 이 게임의 확정된 그림 곁에
        im, xs = lineup(G, g, light=at); im = up(im, Z); [tag(im, k, x, name, Z, tk) for k, x in xs]; im.save(os.path.join(out, '기준과' + (f'_{n}' if n > 1 else '') + '.png'))
    F, C = G.stage.get('fight'), G.stage.get('crowd'); small = C and S.get('height') <= C.get('height', G.hero * 1.5)
    for k, p in L:
        im = None
        if S.prop: im = up(placed(G, p, foot(p), wide, spots), Z); t, o = '놓은', {'label': under(spots[0])} if spots else {}
        elif small:
            f = foot(p); im = up(compose(G, C.get('scene', 'row'), [(p.transpose(Image.FLIP_LEFT_RIGHT), (p.width - f[0], f[1]), (x, y)) if r else (p, f, (x, y)) for x, y, r in C['at']]), Z); t, o = '떼', C
        elif F: im = up(compose(G, 'fight', [(p, foot(p), F['at'])]), Z); t, o = '싸움', F
        if im: tag(im, N[k], *o.get('label', (round(W * .07), round(H * .163))), Z, tk); (im.transpose(Image.ROTATE_270) if G.get('rotate') and not a.flat and not S.prop else im).save(os.path.join(out, f'{t}_{k}.png'))
        if con and not one:
            v = max(q(.235), wide // 2 + 14); xl, xr = mid - v, mid + v; im = concept_on(up(compose(G, 'row', [(p, foot(p), (xr, row))], at), Z), S, 'row', (xl, row), Z, at); tag(im, '시안', xl, name, Z, tk); tag(im, N[k], xr, name, Z, tk); im.save(os.path.join(out, f'시안과_{k}.png'))
    print(out, '에', ', '.join(sorted(f for f in os.listdir(out) if f.endswith('.png'))))


if __name__ == '__main__': main()
