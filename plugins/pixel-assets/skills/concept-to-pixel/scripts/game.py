#!/usr/bin/env python3
"""게임 카드를 만든다. 게임마다 한 번이면 된다. 카드는 그림 폴더의 game-card/에 들어가고, 다른 도구가 모두 이것을 읽는다.

python game.py new <그림 폴더> --shot 화면.png --y 182 --hero 40 [--view top|side] [--span 60 480] [--zoom 4] [--crop x0 y0 x1 y1] [--black 검은판.png --white 흰판.png] [--name 이름] [--like <다른 게임의 game-card>]
    게임 화면을 찍은 그림으로 만든다. 적이 없는 빈 자리가 좋다. 확대해서 찍혔으면 몇 배인지 찾아 1배로 되돌린다
    y는 그림의 발이 닿을 바닥 줄, hero는 주인공의 키, span은 그림을 세워도 되는 가로 자리(주인공이 선 데를 비킨다). 모두 1배 점이다
    black, white는 그 순간 적이 그려질 차례에 화면을 덮는 검은 판과 흰 판을 두고 찍은 것. 주면 게임의 빛까지 입혀 볼 수 있다
    like를 주면 그 카드의 "중요하게 보는 것"(keep, free, quality)을 가져온다. 화면과 아트 테마는 가져오지 않는다
python game.py new <그림 폴더> --plain 480x270 --y 180 --hero 32 [--view side] [--behind "#7ec0ee"] [--floor "#5b8c3a"]
    화면이 아직 없는 게임. 민바탕에 주인공 키만 한 그림자를 세운다. 화면이 생기면 다시 만든다
python game.py add <그림 폴더> fight --shot 싸움.png --at 197,194 [--black … --white …]     보스와 싸우는 화면(체력 줄과 단추까지)
python game.py add <그림 폴더> crowd --at 172,150 232,204 404,142,1                         작은 적 여럿이 설 자리. 끝의 1은 좌우를 뒤집는다
python game.py add <그림 폴더> back --name 바닥 --shot 화면.png --black 검은판.png --white 흰판.png     바닥, 벽, 먼 풍경이 깔리는 자리
    black, white는 게임이 그 배경을 그릴 차례에 같은 모양을 온통 까맣게, 하얗게 칠하고 찍은 것. 깔리는 자리와 그 위의 빛과 물건이 여기서 나온다. 화면은 적을 세우는 화면과 같은 자리에서 찍는다
    산줄기처럼 새 그림의 윤곽이 지금과 달라질 것이면 모양을 따르지 않고 화면 온 데를 칠하고, 그것만 그리지 않은 화면을 --bare 뺀화면.png로 함께 준다
    두 판을 뜰 수 없으면 --area "0,60 510,60 510,270 0,270"처럼 적을 세우는 화면에서 깔리는 자리를 따라 적는다. 그 안에 서 있던 물건은 덮인다
python game.py ref <그림 폴더> 문지기=그림.png [왕=왕.png …] [--box x0 y0 x1 y1] [--why "고른 까닭"]
    이 게임에서 사람이 확정한 그림을 기준 그림으로 넣는다(투명 바탕, 1배). 쓰인 색을 뽑아 색표를 새로 만들고, 화면에 세운 game-card/theme.png를 낸다. box는 여러 동작이 이어진 그림에서 한 장만 자를 때
    소품이면 --kind 소품을 붙인다. 다음 소품을 견줄 때 이 그림이 먼저 곁에 선다. 바닥, 벽, 먼 풍경이면 --kind 배경: 세우지 않고 색표와 다음 배경의 문서에만 쓴다
python game.py hero <그림 폴더> 주인공.png [--box x0 y0 x1 y1]     주인공 한 장(투명 바탕, 1배). 소품 곁에 세워 크기와, 주인공이 묻히지 않는지를 본다. 없으면 잿빛 그림자가 선다
python game.py show <그림 폴더>     카드를 글로 적고, 자리를 화면 위에 표시한 game-card/check.png를 낸다
"""
import argparse, os, sys
sys.dont_write_bytecode = True
from asset import *

VIEW = {'top': (.2, '비스듬히 내려다본다. 바닥에 놓인 원은 가로 3, 세로 2쯤의 타원이다'), 'side': (.07, '옆에서 본다. 발은 모두 한 줄에 닿는다')}
SIZES = {'졸개': (.9, 1.15), '정예': (1.5, 1.75), '중간 보스': (2, 2.5), '큰 보스': (2.4, 3.1)}   # 주인공 키의 몇 배. 처음 만든 게임에서 잘 맞은 비율이라 새 게임에서는 고쳐 쓴다


def unzoom(im, z=None):
    """확대해서 찍힌 화면을 1배로 되돌린다. 색이 바뀌는 자리가 몇 칸마다 오는지 센다. (그림, 배율)"""
    a = np.asarray(im.convert('RGB'), float); o = (0, 0)
    if not z:
        z = 1
        for k in range(2, 13):
            r = []
            for ax in (0, 1): g = np.abs(np.diff(a, axis=ax)).mean((1 - ax, 2)); s = [g[i::k].sum() for i in range(k)]; r.append(((max(s) / max(g.sum(), 1e-6) - 1 / k) / (1 - 1 / k), (int(np.argmax(s)) + 1) % k))
            if min(v for v, _ in r) > .6: z = k; o = (r[0][1], r[1][1])
    if z == 1: return im.convert('RGB'), 1
    if z != int(z): return im.convert('RGB').transform((int(im.width / z), int(im.height / z)), Image.AFFINE, (z, 0, 0, 0, z, 0), Image.NEAREST), z
    z = int(z); h, w = (a.shape[0] - o[0]) // z, (a.shape[1] - o[1]) // z; b = a[o[0]:o[0] + h * z, o[1]:o[1] + w * z].reshape(h, z, w, z, 3); e = 1 if z > 2 else 0
    return Image.fromarray((b[:, e:z - e, :, e:z - e].mean((1, 3)) + .5).astype(np.uint8)), z


def shot(a, d, name):
    """화면 그림을 1배로 넣고, 빛 판이 있으면 함께 넣는다. 카드에 적을 것을 돌려준다"""
    op = lambda f: (lambda i: i.crop(a.crop) if a.crop else i)(Image.open(f)); im, z = unzoom(op(a.shot), a.zoom); im.save(os.path.join(d, f'stage_{name}.png')); r = {'image': f'stage_{name}.png'}
    print(f'화면 {im.width}x{im.height}점' + (f' ({z}배로 찍힌 것을 되돌렸다)' if z != 1 else ''))
    if im.width > 1100: print('<- 너무 크다. 확대해서 찍힌 그림인데 배율을 못 찾은 것 같다. 게임을 1배로 찍거나 --zoom을 준다')
    if a.black and a.white:
        b, w = [np.asarray(unzoom(op(f), z)[0], float) for f in (a.black, a.white)]
        if b.shape != w.shape or b.shape[:2] != (im.height, im.width): sys.exit(f'검은 판, 흰 판의 크기가 화면과 다르다: {b.shape[1::-1]}, {w.shape[1::-1]}')
        Image.fromarray(np.concatenate([np.clip(w - b, 0, 255), b]).astype(np.uint8)).save(os.path.join(d, f'light_{name}.png')); r['light'] = f'light_{name}.png'
    if getattr(a, 'bare', None):
        i = unzoom(op(a.bare), z)[0]
        if i.size != im.size: sys.exit(f'뺀 화면의 크기가 화면과 다르다: {i.size}')
        i.save(os.path.join(d, f'bare_{name}.png')); r['bare'] = f'bare_{name}.png'
    return r, im


def new(a):
    d = os.path.join(a.dir, 'game-card'); p = os.path.join(d, 'card.json')
    if os.path.exists(p) and not a.force: sys.exit(f'{p}이 이미 있다. 화면을 다시 만들려면 --force (적어 둔 글과 기준 그림은 그대로 둔다)')
    old = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}; os.makedirs(d, exist_ok=True); tilt, say = VIEW[a.view]; st = start()
    if a.like: g = json.load(open(os.path.join(a.like, 'card.json') if os.path.isdir(a.like) else a.like, encoding='utf-8')); st.update({k: g[k] for k in ('keep', 'free', 'quality') if k in g}); old = {**{k: g[k] for k in ('props', 'backs') if k in g}, **old}; print('중요하게 보는 것을 가져왔다:', ', '.join(st['keep']))
    if a.plain:
        w, h = (int(v) for v in a.plain.lower().split('x')); f = rgb(a.floor or ('#4a4f63' if a.view == 'side' else '#33384c')); b = rgb(a.behind) if a.behind else f if a.view == 'top' else tuple(min(255, v + 40) for v in f)
        im = Image.new('RGB', (w, h), b); g = ImageDraw.Draw(im)
        if a.view == 'side': g.rectangle((0, a.y, w, h), fill=f); g.line((0, a.y, w, a.y), fill=tuple(max(0, v - 30) for v in f))
        x = a.hero; standin(im, x, a.y if a.view == 'side' else min(h - 4, a.y + a.hero), a.hero, tuple(max(0, v - 60) if sum(b) > 300 else min(255, v + 70) for v in b)); im.save(os.path.join(d, 'stage_row.png')); r = {'image': 'stage_row.png'}; a.span = a.span or ([a.hero * 2, w] if a.view == 'side' else None); print(f'민바탕 {w}x{h}점. 게임 화면이 생기면 --shot으로 다시 만든다')
    elif a.shot: r, im = shot(a, d, 'row')
    else: sys.exit('--shot이나 --plain 가운데 하나를 준다')
    if not 0 < a.y < im.height: sys.exit(f'바닥 줄 y {a.y}이 화면(높이 {im.height}) 밖이다')
    r['y'] = a.y
    if a.light_x: r['light_x'] = a.light_x
    if a.span: r['span'] = list(a.span)
    x0, x1 = a.span or (0, im.width); q = np.asarray(im)[max(0, a.y - round(a.hero * 1.2)):max(1, a.y - 3), x0:x1].reshape(-1, 3); c = a.behind or '#%02x%02x%02x' % tuple(int(v) for v in np.median(q, 0))
    j = {'name': a.name or old.get('name', ''), 'hero': a.hero, 'zoom': old.get('zoom') or max(2, round(2040 / im.width)), 'rotate': old.get('rotate', False), 'colors': old.get('colors', 60), 'behind': c, 'tilt': tilt, 'shadow': old.get('shadow', 1),
         'sizes': old.get('sizes') or {k: f'{round(a.hero * u)}~{round(a.hero * v)}' for k, (u, v) in SIZES.items()}, 'rules': old.get('rules') or {**st['rules'], '시점': say}, 'theme': old.get('theme') or st['theme'], **{k: old[k] for k in ('palette', 'refs', 'props', 'backs', 'normal') if k in old},
         'keep': old.get('keep') or st['keep'], 'free': old.get('free') or st['free'], 'quality': old.get('quality') or st['quality'], 'stage': {**old.get('stage', {}), 'row': r}}
    open(p, 'w', encoding='utf-8').write(dump(j)); print(p); show(a)


def add(a):
    G = Game(a.dir); at = [[int(v) for v in t.split(',')] for t in a.at or []]
    if a.what != 'back' and not at: sys.exit('--at으로 설 자리를 준다')
    if a.what == 'back':
        if not a.name or a.name in ('row', 'fight', 'crowd') or bool(a.area) == bool(a.shot and a.black and a.white): sys.exit('--name과 함께, --shot --black --white 셋이나 --area 하나를 준다')
        G.stage[a.name] = {'back': True, **({**{k: v for k, v in G.stage['row'].items() if k in ('image', 'light')}, 'area': [[round(float(v)) for v in p.split(',')] for p in a.area.split()]} if a.area else shot(a, G.dir, a.name)[0])}; 
        if a.shot: import lay; print(f'이 화면에 주인공이 서 있는지 본다({a.shot}). 깔아 본 그림에는 이 화면의 주인공이 그대로 나온다'); print('적을 세우는 화면과 카메라가 ' + ('같다. 새 배경 위에 기준 그림도 세워 본다' if lay.same(G, a.name) else '다르다(두 점만 어긋나도 그렇다). 새 배경 위에 기준 그림은 세우지 않는다'))
    elif a.what == 'fight': r, _ = shot(a, G.dir, 'fight'); G.stage['fight'] = {**r, 'at': at[0][:2]}
    else: G.stage['crowd'] = {'scene': 'row', 'at': [(t + [0])[:3] for t in at], 'height': round(G.hero * 1.5)}
    G.save(); show(a)


# ---------- 기준 그림과 색표 ----------
FAMILY = ((15, '분홍, 자주'), (42, '붉은 쪽'), (92, '갈색, 주황, 금'), (125, '노랑, 풀빛'), (165, '초록'), (215, '청록'), (295, '파랑'), (345, '보라'), (361, '분홍, 자주'))   # Oklab의 색상 각도


def palette(ims, most=30):
    """확정된 그림들에 쓰인 색. 비슷한 것은 하나로 모으고, 많이 쓴 색과 조금이라도 뚜렷이 다른 색을 남긴다"""
    N = {}; E = {}
    for im in ims:
        a = np.asarray(im); M = a[..., 3] > 127; p = np.pad(M, 1); R = M & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
        for Q, m, u in ((M, N, 1 / max(1, M.sum())), (R, E, 1 / max(1, R.sum()))):   # 금관의 가지처럼 가는 것은 온통 가장자리다. 그 색도 센다
            for c, n in zip(*np.unique(a[Q][:, :3], axis=0, return_counts=True)): c = tuple(int(v) for v in c); m[c] = m.get(c, 0) + n * u / len(ims)
    line, share = max(E.items(), key=lambda t: t[1]); C = sorted(N, key=lambda c: -N[c]); V = {c: lab(np.array(c)) for c in C}; keep = []; got = 0; tot = sum(N.values()); C = [c for c in C if share <= .3 or np.linalg.norm(V[c] - lab(np.array(line))) >= 3]
    for c in C:
        d = min((float(np.linalg.norm(V[c] - V[k])) for k in keep), default=99)
        if d < 3: got += N[c]; continue
        if got < .93 * tot or d > 9: keep.append(c); got += N[c]
    keep = keep[:most]; o = {}
    for c in keep:
        v = V[c]; n = '무채색' if np.hypot(v[1], v[2]) < 2.2 else next(k for t, k in FAMILY if np.degrees(np.arctan2(v[2], v[1])) % 360 < t); o.setdefault(n, []).append(c)
    r = {k: ' '.join('#%02x%02x%02x' % c for c in sorted(v, key=lum)) for k, v in sorted(o.items(), key=lambda t: -sum(N[c] for c in t[1]))}
    return {'외곽선': ('#%02x%02x%02x' % line) if share > .3 else '한 가지 색으로 두르지 않는다', **r}


def colours(G):
    """기준 그림의 색표. 소품과 배경을 아무리 넣어도 인물의 색이 밀려나지 않게 따로 뽑는다. 소품은 거기에만 있는 색을, 배경은 제 색을 모두(배경의 문서에는 이 줄만 나온다) 한 줄씩 더한다"""
    I = [(i, v.get('kind')) for _, i, _, v in G.refs()]; back = [Image.open(os.path.join(G.dir, v['file'])).convert('RGBA') for v in G.get('refs', {}).values() if v.get('kind') == '배경']
    if not I: return palette(back)
    body = [i for i, d in I if d != '소품']; P = palette(body or [i for i, _ in I]); hexes = lambda q: [c for x in q.values() if x.startswith('#') for c in x.split()]
    for k, L in (('소품', [i for i, d in I if d == '소품'] if body else []), ('배경', back)):
        V = [lab(np.array(rgb(c))) for c in hexes(P)]; more = sorted({c for c in hexes(palette(L)) if k == '배경' or min(np.linalg.norm(lab(np.array(rgb(c))) - v) for v in V) >= 3}, key=lambda c: lum(rgb(c))) if L else []
        if more: P[k] = ' '.join(more)
    return P


def clear(p, box):
    """바탕이 투명한 그림을 몸에 꼭 맞게 잘라 온다"""
    im = Image.open(p).convert('RGBA'); im = im.crop(box) if box else im
    if np.asarray(im)[..., 3].min() > 8: sys.exit(f'{p}의 바탕이 투명하지 않다. 몸만 남긴 투명 PNG로 준다')
    return im.crop(im.getbbox())


def hero(a):
    G = Game(a.dir); im = clear(found(a.dir, a.pic), a.box); f = os.path.join(G.dir, 'hero.png'); im.save(f); print(f'{f}: {im.width}x{im.height}점. 카드의 주인공 키는 {G.hero}점' + (' <- 다르다. 1배 그림인지, 다른 것이 함께 잘렸는지 본다' if abs(im.height - G.hero) > max(3, G.hero * .12) else ''))


def ref(a):
    G = Game(a.dir); d = os.path.join(G.dir, 'refs'); os.makedirs(d, exist_ok=True); R = G.j.setdefault('refs', {})
    for t in a.pics:
        k, p = t.split('=', 1); p = found(a.dir, p); back = a.kind == '배경'; im = Image.open(p).convert('RGBA') if back else clear(p, a.box); f = f'{k}.png'; im.save(os.path.join(d, f)); m = np.asarray(im)[..., 3] > 127
        R[k] = {'file': f'refs/{f}', **({} if back else {'foot': sole(im)}), **({'kind': a.kind} if a.kind else {}), **({'why': a.why} if a.why else {})}; print(f'{k}: {im.width}x{im.height}점, {len(np.unique(np.asarray(im)[m][:, :3], axis=0))}색')
    if a.drop: [R.pop(k, None) for k in a.drop.split(',')]
    G.j['palette'] = colours(G); o = {}
    for k, v in G.j.items():   # 색표와 기준 그림은 테마 바로 뒤에 둔다
        if k in ('palette', 'refs'): continue
        o[k] = v
        if k == 'theme': o['palette'] = G.j['palette']; o['refs'] = R
    G.j = o; G.save(); print('색표(어두운 색부터)'); [print(f'  {k}: {v}') for k, v in G.j['palette'].items()]; themepic(G)


def themepic(G):
    """기준 그림을 게임 화면에 세우고, 아래에 색표를 놓는다"""
    from stage import lineup, tag, compose
    R = [(k, i, f) for k, i, f, _ in G.refs()]; T = [] if R else [up(compose(G, 'row', []), G.zoom)]
    while R:   # 한 줄에 다 못 서면 아래에 이어 세운다
        im, xs = lineup(G, R); n = len(xs); t = max(i.getbbox()[3] - i.getbbox()[1] for _, i, _ in R[:n]); T.append(up(im.crop((0, max(0, G.y - t - 14), G.W, min(G.H, G.y + 22))) if T else im, G.zoom)); R = R[n:]
    P = G.get('palette', {}); h = 30; rows = [(k, v.split()) for k, v in P.items() if v.startswith('#')]; o = Image.new('RGB', (T[0].width, sum(i.height + 8 for i in T) + 16 + len(rows) * (h + 8)), (24, 22, 34)); y = 0
    for i in T: o.paste(i, (0, y)); y += i.height + 8
    d = ImageDraw.Draw(o); y += 6
    for k, v in rows:
        tag(o, k, 90, y - 2, 1, 1)
        for i, c in enumerate(v): d.rectangle((190 + i * 62, y, 190 + i * 62 + 56, y + h - 4), fill=rgb(c))
        y += h + 8
    f = os.path.join(G.dir, 'theme.png'); o.save(f); print(f'{f}: 기준 그림과 색표')


def show(a):
    G = Game(a.dir); z = max(2, round(1440 / G.W)); ft = font(16)[0]; T = []
    def mark(n, pts, line=None):
        im = up(Image.fromarray(G.scene(n)[0].astype(np.uint8)), z); d = ImageDraw.Draw(im)
        if line: d.line((0, line * z, im.width, line * z), fill=(90, 230, 255), width=2)
        for x, y, h, c, t in pts: d.line((x * z, (y - h) * z, x * z, y * z), fill=c, width=3); d.line(((x - 6) * z, y * z, (x + 6) * z, y * z), fill=c, width=3); d.line(((x - 6) * z, (y - h) * z, (x + 6) * z, (y - h) * z), fill=c, width=3); d.text((x * z + 6, (y - h) * z + 2), t, fill=c, font=ft, stroke_width=2, stroke_fill=(0, 0, 0))
        T.append(im)
    P = [(G.x0 + 10, G.y, G.hero, (255, 220, 90), f'hero {G.hero}')]; S = [(k, int(str(v).split('~')[-1])) for k, v in G.get('sizes', {}).items()]
    for i, (k, h) in enumerate(S): P.append((G.x0 + round((i + 1) * (G.x1 - G.x0) / (len(S) + 1)), G.y, h, (255, 140, 200), str(h)))
    mark('row', P, G.y)
    if 'fight' in G.stage: x, y = G.stage['fight']['at']; mark('fight', [(x, y, S[-1][1] if S else G.hero * 3, (255, 140, 200), 'fight')])
    if 'crowd' in G.stage: mark(G.stage['crowd'].get('scene', 'row'), [(x, y, G.hero, (150, 255, 150), '<' if f else '>') for x, y, f in G.stage['crowd']['at']])
    B = [k for k, v in G.stage.items() if v.get('back')]
    for k in B: E, _, _, K = G.back(k); E = E.copy(); E[~K] *= .25; im = up(Image.fromarray(E.astype(np.uint8)), z); ImageDraw.Draw(im).text((8, 8), f'back {B.index(k) + 1}', fill=(255, 220, 90), font=ft, stroke_width=2, stroke_fill=(0, 0, 0)); T.append(im)
    o = Image.new('RGB', (max(i.width for i in T), sum(i.height + 8 for i in T) - 8), (255, 255, 255)); y = 0
    for i in T: o.paste(i, (0, y)); y += i.height + 8
    f = os.path.join(G.dir, 'check.png'); o.save(f); E = []; laid = '배경이 깔리는 자리(밝게 남긴 데): ' + (', '.join(f'{i}. {k} 화면의 {G.back(k)[3].mean() * 100:.0f}%' for i, k in enumerate(B, 1)) or '없음')
    if a.cmd == 'add': print(*([laid] if B else []), f'{f}를 열어 방금 넣은 자리가 맞는지 본다', sep='\n'); return
    print(f'\n[화면] {G.W}x{G.H}점, 기기에서 {G.zoom}배. 바닥 줄 y {G.y}. 주인공 {G.hero}점. 그림 뒤의 색 {G.get("behind")}. 한 장 {G.get("colors", 60)}색까지'); print('키:', ', '.join(f'{k} {v}' for k, v in G.get('sizes', {}).items())); print('게임 빛:', tone(G.tint())); print(laid)
    for t, k in (('규칙', 'rules'), ('아트 테마', 'theme'), ('색표', 'palette')):
        if G.get(k): print(f'\n[{t}]'); [print(f'{n}: {v}') for n, v in G.get(k).items()]; E += [n for n, v in G.get(k).items() if blank(v)]
    print('기준 그림:', ', '.join(G.get('refs', {})) or '없음'); print('\n[시안에서 중요하게 보는 것] 위에 있을수록 중요하다'); [print(f'{i}. {k}: {v}') for i, (k, v) in enumerate(G.keep.items(), 1)]; print('바꿔도 되는 것:', G.of('free')); [print(f'{t}에서 보는 것' + ('' if k in G.j else '(처음 목록)') + ':', ', '.join(G.of('keep', t)), '/ 바꿔도 되는 것:', G.of('free', t)) for t, k in (('소품', 'props'), ('배경', 'backs'))]; print('노멀맵:', {'+y': '쓴다. 초록은 위', '-y': '쓴다. 초록은 아래'}.get(G.get('normal'), '쓰지 않는다'))
    on = G.get('measure') or measured(G.keep); print('자동으로 재는 것:', ', '.join(on) or '없음', '/ 눈으로 보는 것:', ', '.join(k for k in G.keep if not measured([k])) or '없음'); print('\n[완성도에서 보는 것]'); [print(f'- {k}: {v}') for k, v in G.quality.items()]
    print(f'\n{f}를 열어 바닥 줄과 키가 맞는지 본다'); E and print('card.json에서 채울 것:', ', '.join(E))


if __name__ == '__main__':
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = P.add_subparsers(dest='cmd', required=True)
    q = s.add_parser('new'); w = s.add_parser('add')
    for n in (q, w): n.add_argument('dir'); n.add_argument('--shot'); n.add_argument('--zoom', type=float); n.add_argument('--crop', type=int, nargs=4); n.add_argument('--black'); n.add_argument('--white')
    q.add_argument('--y', type=int, required=True); q.add_argument('--hero', type=int, required=True); q.add_argument('--plain'); q.add_argument('--view', choices=list(VIEW), default='top'); q.add_argument('--span', type=int, nargs=2); q.add_argument('--light-x', type=int); q.add_argument('--behind'); q.add_argument('--floor'); q.add_argument('--name'); q.add_argument('--like'); q.add_argument('--force', action='store_true')
    w.add_argument('what', choices=['fight', 'crowd', 'back']); w.add_argument('--at', nargs='+'); w.add_argument('--name'); w.add_argument('--area'); w.add_argument('--bare'); w = s.add_parser('ref'); w.add_argument('dir'); w.add_argument('pics', nargs='*'); w.add_argument('--box', type=int, nargs=4); w.add_argument('--why'); w.add_argument('--drop'); w.add_argument('--kind', choices=['소품', '배경']); w = s.add_parser('hero'); w.add_argument('dir'); w.add_argument('pic'); w.add_argument('--box', type=int, nargs=4)
    s.add_parser('show').add_argument('dir'); a = P.parse_args(argv()); {'new': new, 'add': add, 'ref': ref, 'hero': hero, 'show': show}[a.cmd](a)
