"""이어 붙이는 그림(바닥, 벽, 먼 풍경)을 게임 화면에 까는 셈. 종류가 배경이면 prep.py new, look.py, stage.py가 이것을 부른다. 따로 돌리지 않는다.

한 장을 되풀이해 깔고 게임의 빛을 그대로 곱하고 더한다. 카드에 그 자리의 검은 판과 흰 판이 있으면(game.py add … back) 그 위에 그려지는 주인공, 기둥, 등불, 비, 체력 줄이 모두 제자리에 남는다.
"""
import json, os, sys
sys.dont_write_bytecode = True
from PIL import ImageFilter
from asset import *

FAR = {'밝기': (9, 7), '물듦': 4}   # 시안 조각의 평균 색과 이만큼 넘게 다르면 알린다. look.py의 부위 색과 같은 값


# ---------- 까는 셈 ----------
def spread(a, at, wrap, shape):
    """그림(배열)을 화면 크기로 되풀이한다. at은 그림의 왼쪽 위가 올 자리. (깔린 것, 그림이 있는 곳)"""
    y, x = np.arange(shape[0]) - int(at[1]), np.arange(shape[1]) - int(at[0]); h, w = a.shape[:2]; y, x = y % h if 'y' in wrap else y, x % w if 'x' in wrap else x
    return a[np.clip(y, 0, h - 1)][:, np.clip(x, 0, w - 1)], ((y >= 0) & (y < h))[:, None] & ((x >= 0) & (x < w))


def layers(p):
    """먼 풍경의 겹: [(이름, 그림)] 먼 것부터. 겹이 아니면 그림 하나"""
    d = os.path.dirname(os.path.abspath(p)); f = os.path.join(d, 'layers.json'); N = json.load(open(f, encoding='utf-8')) if os.path.exists(f) and os.path.basename(p) == 'pic.png' else []
    return [(n, Image.open(os.path.join(d, n + '.png')).convert('RGBA')) for n in N] or [('', Image.open(p).convert('RGBA'))]


def slid(p, wrap, v=0):
    """카메라가 옮겨 간 뒤의 한 장. 겹마다 흐르는 빠르기가 달라 서로 어긋난다. v=0이면 그린 그대로"""
    L = layers(p); o = Image.new('RGBA', L[0][1].size)
    for i, (_, im) in enumerate(L, 1): a = np.asarray(im); o.alpha_composite(Image.fromarray(np.roll(a, -round(v * .61 * a.shape[1] * i / len(L)), 1) if v and 'x' in wrap else a))
    return o


def normals(p):
    """그림 곁의 노멀맵을 (오른쪽, 위, 앞)으로. 없으면 None"""
    f = os.path.splitext(p)[0] + '_normal.png'; return np.asarray(Image.open(f).convert('RGB'), float) / 127.5 - 1 if os.path.exists(f) else None


def glow(n, lamp, shape, squash, r, z=.26):
    """불빛 하나가 점마다 주는 밝기. n이 있으면 빛 쪽을 보는 점은 더, 등진 점은 덜 받는다. 평평한 점은 노멀맵이 없을 때와 같다"""
    y, x = np.mgrid[0:shape[0], 0:shape[1]] + .5; d = np.stack([(lamp[0] - x) / r, (y - lamp[1]) / r / squash, np.full(shape, z)], -1); f = np.clip(1 - np.hypot(d[..., 0], d[..., 1]), 0, 1) ** 1.7; l = d / np.linalg.norm(d, axis=-1, keepdims=True)
    return (f if n is None else f * np.clip(1 + 1.5 * ((n * l).sum(-1) - l[..., 2]), 0, 3))[..., None] * np.array([1.05, .92, .72])


def under(S):
    """이 그림보다 먼저 깔아 둘 것(asset.json의 over). 새로 만든 바닥 위에 벽이나 문양을 얹어 볼 때"""
    o = []
    for p in S.get('over', []): p = found(S.dir, p); o.append((Asset(climb(os.path.dirname(os.path.abspath(p)), lambda q: q if os.path.exists(os.path.join(q, 'asset.json')) else None)), p))
    return o


def screen(G, L, v=0, lamp=None, relief=True):
    """깐 화면(실수 배열). L: [(작업, 그림의 길)]. lamp를 주면 게임 빛을 낮추고 그 자리에 불빛 하나를 켠다"""
    B = [S.get('on') for S, _ in L]; out = G.back(next((n for n in B if G.stage.get(n, {}).get('bare')), B[0]))[0].copy()
    for S, p in L:
        E, M, A, K = G.back(S.get('on')); c, q = spread(np.asarray(slid(p, S.wrap, v), float), S.at, S.wrap, E.shape[:2]); q = q & K & (c[..., 3] > 127)
        if lamp:
            n = normals(p) if relief else None; n = None if n is None else spread(n, S.at, S.wrap, E.shape[:2])[0]
            if n is not None and S.get('normal') == '-y': n = n * [1, -1, 1]
            M = M * .55 + glow(n, lamp, E.shape[:2], squash(G), G.H * .62) * .75
        out[q] = (A + M * c[..., :3])[q]
    return out


def move(S, on):
    """카드의 다른 자리에 깔아 본다. 어긋남은 없는 셈 친다: 같은 그림이 두 곳에서 다 물러나 있는지, 빛이 다른 데서 어떤지만 본다"""
    if on not in S.game.stage: sys.exit(f'카드에 "{on}"이라는 깔리는 자리가 없다(있는 것: {", ".join(k for k, v in S.game.stage.items() if v.get("back")) or "없음"})')
    S.j['on'] = on


def squash(G): return .7 if G.get('tilt', .2) > .12 else 1.   # 비스듬히 내려다보는 바닥은 세로가 눌려 보인다. 불빛이 퍼지는 모양에만 쓴다
def same(G, on):
    """그 자리를 찍은 화면이 그림을 세우는 화면(row)과 같은 카메라인가. 배경이 안 깔리는 데가 똑같으면 같은 화면이다"""
    E, M, A, K = G.back(on); R = G.scene('row')[0]; q = G.stage.get(on, G.stage['row']); return q['image'] == G.stage['row']['image'] or (E.shape == R.shape and (K.all() or np.abs(A - R)[~K].mean() < 6))


def cast(S):
    """깐 화면에 도구가 세울 인물: 배경보다 먼저 보여야 하는 것들이다. 빛 판으로 찍은 화면이면 주인공은 이미 서 있다. 바닥에 한 번 얹는 작은 것이면 가리지 않게 아무도 세우지 않는다"""
    G, on = S.game, S.get('on')
    if not same(G, on) or not (S.wrap or S.W > G.W / 2): return []
    return ([] if G.stage.get(on, {}).get('back') and not G.stage[on].get('area') else [('주인공', *G.body())]) + [(k, i, f) for k, i, f, v in sorted(G.refs(), key=lambda t: t[1].height) if v.get('kind') != '소품'][:1]


def stand(S, out):
    from stage import lineup
    G = S.game; L = cast(S)
    if not L: return Image.fromarray(np.clip(out + .5, 0, 255).astype(np.uint8))
    keep = G.scene('row'); G._s['row'] = (out, *keep[1:]); im = lineup(G, L, label=False)[0]; G._s['row'] = keep; return im


def tint(S): E, M, A, K = S.game.back(S.get('on')); q = K & (M.max(-1) > .2); return np.median(M[q], 0) if q.any() else np.ones(3)   # 그 자리에서 게임이 색을 몇 배로 바꾸는가
def sample(S, im, w, h, z):
    """게임 빛에서 w x h만큼 깐 조각. look.py big이 쓴다"""
    c = spread(np.asarray(im.convert('RGBA'), float), (0, 0), S.wrap, (h, w))[0]; k = c[..., 3:] / 255; return up(Image.fromarray((c[..., :3] * tint(S) * k + np.array(S.bg, float) * (1 - k)).astype(np.uint8)), z)


# ---------- 재기 ----------
def soft(c, r, wrap):
    k = int(3 * r + 1)
    for ax, q in ((0, 'y'), (1, 'x')): w = [(0, 0)] * c.ndim; w[ax] = (k, k); c = np.pad(c, w, 'wrap' if q in wrap else 'edge')
    return blur(c, r)[k:-k, k:-k]


def seam(a, ax):
    """맞닿는 두 끝의 차이가 그 곁의 네 줄보다 몇 배나 튀는가. 잘 이어진 바닥은 백에 아흔아홉이 1.3보다 작고, 아무 데나 자른 바닥은 열에 아홉이 1.3보다 크다. 벽돌처럼 반듯한 것은 잘못 잘려도 작게 나온다"""
    c = np.where(a[..., 3:] > 0, lab(a[..., :3]), -20.); d = np.abs(c - np.roll(c, -1, ax)).mean((1 - ax, 2)); return float(d[-1] / max(d[:4].max(), d[-5:-1].max(), np.median(d), .5))


def spots(a, wrap, r, most=3):
    """깔았을 때 줄지어 보일 자리: 실눈으로 봐도 이어지는 쪽의 이웃과 다른 덩어리. (x, y, 무엇이 다른가)"""
    E = soft(lab(a[..., :3]), r, wrap); d = E - E.mean(tuple(i for i, q in enumerate('yx') if q in wrap), keepdims=True); o = []; H, W = d.shape[:2]; gy, gx = np.mgrid[0:H, 0:W]
    e = np.stack([np.abs(d[..., 0]), np.hypot(d[..., 1], d[..., 2])]); u = e / np.maximum(3 * np.sqrt((e ** 2).mean((1, 2))), (6, 3))[:, None, None]; e = u.max(0)   # 밝기와 색을 따로 본다. 돌마다 밝기가 달라도 하나뿐인 이끼는 색으로 드러난다
    while len(o) < most and e.max() > 1:
        y, x = np.unravel_index(np.argmax(e), e.shape); o.append((int(x), int(y), '색이 다르다' if u[1, y, x] > u[0, y, x] else '밝다' if d[y, x, 0] > 0 else '어둡다')); dx, dy = np.abs(gx - x), np.abs(gy - y); dx, dy = np.minimum(dx, W - dx) if 'x' in wrap else dx, np.minimum(dy, H - dy) if 'y' in wrap else dy; e = np.where(np.hypot(dx, dy) < r * 4, 0, e)
    return o


def times(card, on, W, H, wrap):
    """한 화면에 몇 번 되풀이되는가. 바닥은 깔리는 넓이로 센다(좁은 띠에만 깔리면 그 띠의 길이로)"""
    K = card.back(on)[3]; return max(K.sum() / (W * H), K.any(0).sum() / W) if wrap == 'xy' else card.W / W if wrap == 'x' else card.H / H if wrap else 1


def covers(card, on, W, H):
    """이어지는 한 장이 깔리는 자리를 다 덮는가. 그러면 같은 금이 한 화면에 두 번 보이지 않는다"""
    K = card.back(on)[3]; return bool(W >= K.any(0).sum() and H >= K.any(1).sum())


def ripple(c, q):
    """색의 출렁임: 흐린 명암이 얼마나 넓게 퍼져 있나"""
    return float(soft(lab(c), 1.5, '')[q][:, 0].std())


def toward(u): h = np.degrees(np.arctan2(u[2], u[1])); return min((('붉은', 29), ('노란', 105), ('초록', 145), ('청록', 195), ('파란', 262), ('보라', 315)), key=lambda v: abs((h - v[1] + 180) % 360 - 180))[0]   # 색이 어느 쪽으로 기울었나
def blurred(im, z): return im.filter(ImageFilter.GaussianBlur(z * 3))
def over(*I):
    o = Image.new('RGB', (max(i.width for i in I), sum(i.height + 8 for i in I) - 8), (255, 255, 255)); y = 0
    for i in I: o.paste(i, (0, y)); y += i.height + 8
    return o
def on(S, im): o = Image.new('RGBA', im.size, S.bg + (255,)); o.alpha_composite(im); return o.convert('RGB')


def check(V, step=None):
    """look.py <작가 폴더>가 배경일 때 하는 일"""
    S, G = V.S, V.G; W, H = S.W, S.H; wrap = S.wrap; a = V.a; bad = []; L = layers(V.pic); n = len(np.unique(a[V.M][:, :3], axis=0)); side_ = {'x': '왼쪽과 오른쪽이', 'y': '위와 아래가'}
    part = int(((a[..., 3] > 0) & (a[..., 3] < 255)).sum())
    if part: bad.append(f'반투명한 점 {part}개')
    if wrap == 'xy' and not V.M.all(): bad.append(f'비어 있는 점 {int((~V.M).sum())}개. 바닥은 빈틈없이 칠한다')
    if n > G.get('colors', 60): bad.append(f'색이 {n}가지다({G.get("colors", 60)}까지)')
    if S.get('layers') and [k for k, _ in L] != S.get('layers'): bad.append(f'겹이 {", ".join(k or "하나" for k, _ in L)}다. 정한 겹은 {", ".join(S.get("layers"))}')
    for k, im in L:
        for ax, q in ((1, 'x'), (0, 'y')):
            if q in wrap and seam(np.asarray(im), ax) > 1.3: print(f'이음새 {k + "의 " if k else ""}{side_[q]} 맞닿는 줄이 곁의 줄보다 튄다. repeat.png의 눈금 자리에서 끊겨 보이는지 본다')
    E, M, A, K = G.back(S.get('on')); k = times(G, S.get('on'), W, H, wrap); big = wrap == 'xy' and covers(G, S.get('on'), W, H)
    if big: print(f'되풀이 한 화면에 {k:.1f}번쯤 깔린다. 한 장이 화면보다 커서 같은 자리가 두 번 보이지 않는다. 센 것이 모여 있고 쉬는 자리가 있는지 laid.png에서 본다')
    elif wrap == 'xy' or k >= 2: P = spots(a, wrap, max(2.5, G.hero / 10)) if V.M.all() else []; print(f'되풀이 한 화면에 {k:.1f}번쯤 깔린다' + (f'. 줄지어 보일 자리: {" / ".join(f"({x},{y}) {w}" for x, y, w in P)}. repeat.png의 흐린 쪽에서 본다' if P else ''))
    D = concept(S, 1); q = D[..., 3] > 127
    if q.any() and S.get('track') != '탐색' and '색' in (G.get('measure') or measured(S.keep)):
        T = tint(S); c, m, e = [lab(v[:, :3]).mean(0) for v in (D[q], a[V.M], a[V.M][:, :3] * T)]; u, w = m - c, e - c; far = [np.hypot(*v[1:]) for v in (u, w)]; print(f'색     밝기 {m[0]:.0f} (시안 조각 {c[0]:.0f}), 색 {n}가지')
        if abs(T - 1).max() > .03: print(f'물듦   시안과의 색 차이 {far[0]:.1f}, 게임 빛을 받은 뒤에는 {far[1]:.1f}' + (f'({toward(w)} 쪽)' if far[1] >= 1 else '') + f'. {FAR["물듦"]}를 넘으면 딴 색으로 보인다')
        if u[0] > FAR['밝기'][1] or u[0] < -FAR['밝기'][0]: bad.append(f'시안 조각보다 {"밝다" if u[0] > 0 else "어둡다"}')
        if min(far) > FAR['물듦']: bad.append('시안 조각과 색이 다르다')   # 빛을 헤아려 거꾸로 칠한 그림은 그린 대로는 다르고 빛 뒤에 맞는다
    else: print(f'색     {n}가지')
    new = screen(G, under(S) + [(S, V.pic)]); q = K & (M.max(-1) > .3) & (np.abs(new - E).max(-1) > 0)
    if q.mean() > .02 and G.stage.get(S.get('on'), {}).get('light') and not G.stage[S.get('on')].get('area'): q = K & (M.max(-1) > .3); old = G.scene(S.get('on'))[0]; r, r0 = ripple(new, q), ripple(old, q); print(f'출렁임 {r:.1f} (지금 게임의 그 자리는 {r0:.1f}). 클수록 배경이 튀어 그 앞의 것이 묻힌다. 밝기는 지금의 {lum(new[q].mean(0)) / max(lum(old[q].mean(0)), 1):.1f}배')
    N = normals(V.pic); want = S.get('normal')
    if want and N is None and step != '0': bad.append('노멀맵이 없다. B.lift와 B.lean으로 높낮이를 적는다')
    if N is not None: t = N[V.M] if N.shape[:2] == V.M.shape else N.reshape(-1, 3); print(f'높낮이 기운 점 {(t[:, 2] < .97).mean() * 100:.0f}%, 온 그림의 기울기 오른쪽 {t[:, 0].mean():+.2f} 위 {t[:, 1].mean():+.2f} (0에 가까워야 한쪽만 밝아지지 않는다)')
    V.save(compare(S, V.im), 'compare'); z = max(2, round(G.zoom * .75)); g = up(stand(S, new), z); V.save(over(g, blurred(g, z)), 'laid')
    if wrap: V.save(tiled(S, V.im), 'repeat')
    if len(L) > 1: V.save(up(stand(S, screen(G, under(S) + [(S, V.pic)], 1)), z), 'laid_2')
    if N is not None: V.save(lamps(S, V.im, N), 'light')
    if step is not None: V.save(V.im, f'step_{step}')   # 1배 그대로. try에 넣어 지금 것과 견준다
    eye = [k for k in S.keep if measured([k]) != ['색']]   # 배경에서 도구가 재는 것은 색뿐이다
    if eye and S.get('track') != '탐색': print('눈으로 볼 것: ' + ', '.join(eye))
    print('고칠 것: ' + ' / '.join(bad) if bad else '통과 (이어지는지와 색만 봤다. 무엇으로 보이는지, 주인공이 먼저 보이는지는 laid.png를 눈으로 보고 정한다)')


def concept(S, z):
    """시안 조각을 게임 점의 z배로"""
    b = crop(S, 9999, 9999); w, h = b[2] - b[0], b[3] - b[1]; k = 4 if z == 1 else 1; a = np.asarray(S.warp(b, z * k), float); return a.reshape(h, k, w, k, 4).mean((1, 3)) if k > 1 else a


def crop(S, wide=400, tall=260):
    """시안 조각이 그림의 자로 놓인 자리"""
    x, y = S.get('offset', [0, 0]); return x, y, x + min(wide, round(S.cut.width * S.sc)), y + min(tall, round(S.cut.height * S.sc))


def wide(S): return S.cut.width * S.sc > max(240, 1.6 * S.cut.height * S.sc)   # 넓은 띠는 왼쪽 끝만 잘라 견주면 볼 것이 안 나온다. 온 폭을 위아래로 놓는다
def up_to(S, b, im):
    """시안 조각보다 위로 솟은 데까지. 세로로 이어지지 않는 그림에서만"""
    t = im.getchannel('A').getbbox(); return b if 'y' in S.wrap or not t else (b[0], min(b[1], t[1]), *b[2:])


def more(S, b, most=9999):
    """시안 조각 곁에 놓을 내 그림의 자리. 이어지는 쪽으로는 조각의 두 배까지 더 보인다. 조각만큼만 보면 벌어진 틈처럼 드문드문 있는 것이 모자란지 모른다"""
    w, h = b[2] - b[0], b[3] - b[1]; return b if wide(S) else (*b[:2], b[0] + (max(w, min(2 * w, S.W, most - w)) if 'x' in S.wrap else w), b[1] + (max(h, min(2 * h, S.H)) if 'y' in S.wrap else h))


def both(S, im, b, z, c=None): c = c or b; return S.place(b, z), up(on(S, Image.fromarray(spread(np.asarray(im), (-c[0], -c[1]), S.wrap, (c[3] - c[1], c[2] - c[0]))[0])), z)   # (시안 조각, 깐 내 그림)


def compare(S, im):
    """시안 조각과 내 그림. 같은 크기, 같은 자. 빛은 입히지 않는다"""
    q = wide(S); b = up_to(S, crop(S, 1500, 450) if q else crop(S), im); c = more(S, b); w, h = c[2] - c[0], c[3] - c[1]; z = max(1, min(8, 1500 // w, 700 // h)) if q else max(2, min(8, 1600 // (w + b[2] - b[0]), 900 // h)); return (over if q else side)(*(grid(i, e, z, 20) for i, e in zip(both(S, im, b, z, c), (b, c))))


def tiled(S, im):
    """되풀이해 깐 것. 오른쪽(가로로만 이어지거나 가로로 긴 한 장이면 아래)은 실눈으로 본 듯 흐린 것. 둘레의 눈금이 이음새가 지나는 자리다. 화면보다 넓은 띠는 한 화면에 되풀이되지 않으니, 한 장만 반을 밀어 이음새가 가운데에 오게 크게 본다"""
    half = S.wrap == 'x' and S.W >= S.game.W; a = np.roll(np.asarray(im), S.W // 2, 1) if half else np.asarray(im)
    strip = 'y' not in S.wrap or S.W > 2.5 * S.H; n = (3 if 'y' in S.wrap else 1, 1 if half or 'x' not in S.wrap else 3 if S.W * 3 <= (750 if strip and 'y' in S.wrap else 1500) else 2); c = on(S, Image.fromarray(np.tile(a, (*n, 1)))); z = max(1, min(4, 1160 // c.width if not strip else (1600 if half else 1500) // c.width, 1160 // c.height)); g = up(c, z); f = blurred(g, z); o = Image.new('RGB', (g.width + 12, g.height + 12), (255, 255, 255)); o.paste(g, (12, 12)); d = ImageDraw.Draw(o)
    for x in [S.W // 2] if half else [i * S.W for i in range(1, n[1])]: d.line([(12 + x * z, 0), (12 + x * z, 11)], fill=(220, 40, 60), width=2)
    for i in range(1, n[0]): d.line([(0, 12 + i * S.H * z), (11, 12 + i * S.H * z)], fill=(220, 40, 60), width=2)
    return side(o, f.resize((round(f.width * .37), round(f.height * .37)))) if not strip else over(o, f)


def lamps(S, im, n):
    """어두운 데서 등불을 왼쪽, 위, 오른쪽에 하나씩 켜 본 것. 윗줄은 노멀맵 없이, 아랫줄은 노멀맵으로"""
    G = S.game; w, h = min(200, max(S.W, 120)), 120 if 'y' in S.wrap else S.H; c = spread(np.asarray(im, float), (0, 0), S.wrap, (h, w))[0]; n = spread(n, (0, 0), S.wrap, (h, w))[0] * ([1, -1, 1] if S.get('normal') == '-y' else [1, 1, 1]); z = max(2, 1500 // (w * 3)); R = []
    for q in (None, n): R.append(side(*[up(Image.fromarray(np.clip(np.where(c[..., 3:] > 0, c[..., :3] * (np.array([.34, .37, .46]) + glow(q, (w * x, h * y), (h, w), squash(G), max(w, h) * .75)), S.bg), 0, 255).astype(np.uint8)), z) for x, y in ((.12, .5), (.5, .08), (.88, .5))]))
    return over(*R)


def tries(S, L, box=None):
    """look.py try. 견줄 그림마다 진짜 화면에 깔아 늘어놓는다. 안 깔리는 데는 잘라 낸다. box를 주면 그 자리가 화면 가운데에 오게 옆으로 흘린다. L: [(이름, 길)]"""
    G = S.game; at = S.at; y = np.where(G.back(S.get('on'))[3].any(1))[0]; t, b = max(0, y[0] - 30), min(G.H, y[-1] + 9); z, c = max((max(1, min(G.zoom, 2060 // (G.W * c), 2000 // ((b - t) * -(-len(L) // c)))), -c) for c in (1, 2)); c = -c   # 가장 크게 보이는 쪽으로 한 줄이나 두 줄
    if box and 'x' in S.wrap: S.j['at'] = [G.W // 2 - (box[0] + box[2]) // 2, at[1]]
    I = [titled(up(stand(S, screen(G, under(S) + [(S, p)])).crop((0, t, G.W, b)), z), k, 2) for k, p in L]; S.j['at'] = at; return over(*[side(*I[i:i + c]) for i in range(0, len(I), c)])


# ---------- 보여 주기 ----------
def titled(im, t, z):
    """이름을 그림 위의 띠에 적는다. 그림을 가리지 않게"""
    from stage import tag
    o = Image.new('RGB', (im.width, im.height + 20 * z), (24, 22, 34)); o.paste(im, (0, 20 * z)); tag(o, t, im.width / z / 2, 2, z, 1); return o


def show(S, T, L, N, out, judge=False, con=True):
    """stage.py가 배경일 때 하는 일. T: [(이름, 길)], L: [(이름, 그림)], N: 이름표"""
    from stage import tag
    G = S.game; Z, tk = G.zoom, G.k; where = S.get('on'); at = (round(G.W * .07), round(G.H * .163)); path = {k: found(S.dir, p) for k, p in T}; laid = lambda p, v=0: up(stand(S, screen(G, under(S) + [(S, p)], v)), Z)
    if judge:
        import random, tempfile
        J = [p for _, p in T]; random.SystemRandom().shuffle(J); d = tempfile.mkdtemp(); [laid(found(S.dir, p)).save(os.path.join(d, f'{i}.png')) for i, p in enumerate(J, 1)]
        with open(os.path.join(out, 'judge_key.json'), 'w', encoding='utf-8') as f: json.dump({str(i): p for i, p in enumerate(J, 1)}, f, ensure_ascii=False, indent=1)
        print(d, '에', ', '.join(f'{i}.png' for i in range(1, len(J) + 1)), '(짝은 judge_key.json. 답을 받은 뒤에 연다)'); return
    for k, im in L:
        p = path[k]; g = laid(p); tag(g, N[k], *at, Z, tk); g.save(os.path.join(out, f'깐_{k}.png'))
        if len(layers(p)) > 1: g = laid(p, 1); tag(g, N[k], *at, Z, tk); g.save(os.path.join(out, f'깐_{k}_옮긴.png'))
        if con and S.get('track') != '탐색':
            q = wide(S); b = up_to(S, crop(S, 2000, G.H) if q else crop(S, G.W // 2 - 2, G.H), im); z = max(1, min(Z, 2040 // (b[2] - b[0]))) if q else Z; t = both(S, im, b, z, more(S, b, G.W - 2)); (over if q else side)(*(titled(i, n, max(2, round((t[0].width + t[1].width) / 520))) for i, n in zip(t, ('시안', N[k])))).save(os.path.join(out, f'시안과_{k}.png'))
        if normals(p) is not None:
            q = (G.mid, round(G.y - G.H * .2)); g = [up(stand(S, screen(G, under(S) + [(S, p)], 0, q, r)), Z) for r in (False, True)]; [tag(i, t, *at, Z, tk) for i, t in zip(g, (N[k], N[k] + ' 노멀맵'))]; over(*g).save(os.path.join(out, f'빛_{k}.png'))
    if G.stage.get(where, {}).get('light'): g = up(stand(S, G.scene(where)[0].copy()), Z); tag(g, '지금', *at, Z, tk); g.save(os.path.join(out, '깐_지금.png'))
    print(out, '에', ', '.join(sorted(f for f in os.listdir(out) if f.endswith('.png'))), '/ 화면에 도구가 세운 것:', ', '.join(k for k, *_ in cast(S)) or '없음. 보이는 인물은 게임의 것이다')


# ---------- 작업 폴더 만들기 ----------
def sizes(a, card, cut):
    """prep.py sizes. 시안 조각을 여러 크기로 진짜 화면에 겹친다. 사람이 없는 시안에서 크기를 눈으로 정할 때"""
    if a.on not in card.stage: sys.exit(f'카드에 "{a.on}"이라는 깔리는 자리가 없다. game.py add … back으로 넣는다')
    d = cut(a.concept, 'none', a.box)[0]; wrap = '' if a.wrap == 'none' else a.wrap or 'xy'; at = [int(v) for v in (a.at or '0,0').split(',')]; E, M, A, K = card.back(a.on); z = max(1, 1500 // card.W); R = []; ft = font(26)[0]
    for h in a.heights:
        c, q = spread(np.asarray(d.resize((max(1, round(d.width * h / d.height)), round(h)), Image.BOX), float), at, wrap, E.shape[:2]); q = q & K & (c[..., 3] > 127); o = E.copy(); o[q] = (A + M * c[..., :3])[q]; i = up(Image.fromarray(np.clip(o + .5, 0, 255).astype(np.uint8)), z); t = Image.new('RGB', (i.width, i.height + 36), (24, 22, 34)); t.paste(i, (0, 36)); ImageDraw.Draw(t).text((10, 3), f'height {h:g}', fill=(246, 230, 184), font=ft); R.append(t)
    o = over(*R)
    os.makedirs(os.path.join(a.dir, 'brief'), exist_ok=True); f = os.path.join(a.dir, 'brief', 'sizes.png'); o.save(f); print(f, f'오려 낸 자리의 높이가 게임에서 {", ".join(f"{h:g}" for h in a.heights)}점일 때. 고른 숫자를 prep.py new의 --height로 준다. 색은 보지 않는다')


def new(a, card, cut, fill, poly, at):
    """prep.py new --kind 배경"""
    try: W, H = (int(v) for v in (a.size or '').lower().split('x'))
    except ValueError: sys.exit('--size 192x192처럼 한 장의 크기(게임 점)를 준다. 되풀이되는 길이가 그 크기다')
    if bool(a.height) == bool(a.person): sys.exit('--height(오려 낸 자리의 높이가 게임에서 몇 점인가)와 --person(시안 속 사람의 키가 시안의 몇 점인가. 주인공 키에 맞춰 줄인다) 가운데 하나를 준다')
    wrap = '' if a.wrap == 'none' else a.wrap or 'xy'; B = [k for k, v in card.stage.items() if v.get('back')]; where = a.on or (a.name if a.name in B else B[0] if len(B) == 1 else None)
    if a.on and a.on not in B: sys.exit(f'카드에 "{a.on}"이라는 깔리는 자리가 없다(있는 것: {", ".join(B) or "없음"}). game.py add … back으로 넣는다')
    miss = [v for v in a.over or [] if not os.path.exists(v)]
    if miss: sys.exit(f'--over의 그림이 없다: {", ".join(miss)}')
    d, how = cut(a.concept, 'none', a.box, poly); p = os.path.join(a.dir, 'asset.json'); src = os.path.join(a.dir, 'brief', 'concept.png'); d.save(os.path.join(a.dir, 'brief', 'design_cut.png')); d.convert('RGB').save(src); sc = round(a.height / d.height if a.height else card.hero / a.person, 5)
    x, y = 0 if wrap or W > card.W / 2 else card.mid - W // 2, 0 if wrap == 'xy' or H > card.H * .6 else card.y - H; layers_ = [t.strip() for t in (a.layers or '').split(',') if t.strip()]
    w, h = round(d.width * sc), round(d.height * sc); keep = [k for k in card.of('keep', '배경') if (k != '겹' or layers_) and (k != '실루엣' or wrap != 'xy')]   # 빈틈없이 이어지는 바닥에는 겹도 윤곽도 없다
    j = {'name': a.name or os.path.basename(os.path.abspath(a.dir)), 'track': a.track, 'kind': '배경', 'concept': 'brief/concept.png', 'height': H, 'canvas': [W, H], 'foot': [W // 2, H], 'wrap': wrap, **({'on': where} if where else {}), 'at': [round(v) for v in at[0]] if at else [x, y], **({'over': [os.path.relpath(v, a.dir).replace(os.sep, '/') for v in a.over]} if a.over else {}), **({'layers': layers_} if layers_ else {}), **({'normal': card.get('normal')} if card.get('normal') and not layers_ else {}), 'scale': sc, 'offset': [0, 0] if wrap == 'xy' or w > W else [(W - w) // 2, H - h],   # 땅과 만나는 쪽을 맞춘다
         **({} if a.track == '탐색' else {'keep': a.keep.replace(', ', ',').split(',') if a.keep else keep}), 'strong': [], 'ratio': {}, 'ground': {}, 'zooms': {}, 'parts': {}}
    with open(p, 'w', encoding='utf-8') as f: f.write(dump(j))
    S = Asset(a.dir); b = crop(S, 9999, 9999); z = max(2, min(8, 1440 // max(w, h))); S.place(b, z).save(os.path.join(S.brief, 'design.png')); grid(S.place(b, z), b, z).save(os.path.join(S.brief, 'design_grid.png')); T = os.path.join(S.brief, 'TASK.md')
    go = {'xy': f'가로와 세로로 이어진다. 오른쪽 끝은 왼쪽 끝과, 아래 끝은 위 끝과 맞닿는다. 한 화면에 {times(card, where, W, H, wrap):.1f}번쯤 깔린다', 'x': f'가로로 이어진다. 오른쪽 끝이 왼쪽 끝과 맞닿는다. 한 화면에 {card.W / W:.1f}번 놓인다', 'y': f'세로로 이어진다. 아래 끝이 위 끝과 맞닿는다. 한 화면에 {card.H / H:.1f}번 놓인다', '': '이어지지 않는다. 한 번 놓인다. 놓이는 것의 둘레는 비운다'}[wrap]
    if not os.path.exists(T) or a.force:
        with open(T, 'w', encoding='utf-8') as f: f.write(fill('TASK_back.md', S, {'이름': j['name'], '갈래': a.track, 'W': W, 'H': H, '이어짐': go, '사람': card.hero, '겹': ', '.join(layers_), '초록': '아래' if S.get('normal') == '-y' else '위'}))
    print(f'{how}. 시안 조각은 게임에서 {w}x{h}점(시안 1점 = 게임 {sc}점). 그릴 한 장은 {W}x{H}점. {go}'); print(f'깔리는 자리: {where or "카드에 없다. 화면 온 데에 깐다"}, 그림의 왼쪽 위가 {tuple(j["at"])}')
    print('brief/design_grid.png를 눈으로 보고 돌판, 줄눈, 이끼처럼 재료마다(먼 풍경이면 봉우리마다) 한 자리씩 asset.json의 parts에 적은 뒤 prep.py marks를 돌린다. 재료의 색이 재어진다. 그다음 brief/TASK.md의 빈 곳을 채운다')
