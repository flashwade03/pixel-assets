#!/usr/bin/env python3
"""시안을 게임 크기에 맞춰 놓고 자를 만든다.

python prep.py new <작업 폴더> <시안 그림> --height 120 [--name 이름] [--track 디벨롭|탐색] [--keep "실루엣,무기,색의 무게"] [--key auto|none|#ff00ff] [--not-feet "바닥 2"]
    height는 시안 속 몸의 맨 위에서 맨 아래까지(외곽선까지)가 게임에서 몇 점인가. 바탕을 걷고, 캔버스와 발밑 자리를 정하고,
    brief/design.png(시안), brief/design_grid.png(열 점마다 줄을 그은 자), brief/TASK.md(채워 넣을 문서)를 낸다.
    문서의 아트 테마, 규칙, 지킬 것의 칸은 게임 카드(game-card/)에서 온다. 카드가 없으면 game.py new부터 한다.
    바닥에 닿은 자리에 칼끝이나 옷자락처럼 발이 아닌 것이 섞였으면, 찍혀 나온 이름을 --not-feet에 적고 --force로 다시 만든다. 발밑 가운데가 바로잡힌다.
    소품(석등, 문, 나무처럼 서 있거나 매달린 물건)이면 --kind 소품. 바닥에서 떠 있거나 벽에 붙은 것이면 --hang 24처럼 맨 아래가 바닥에서 몇 점 위인지 준다.
    주인공이 걷는 바닥이 아닌 데(물 위, 마당 밖, 단 위)에 놓일 것이면 --at "20,60 492,60"처럼 게임 화면에서 발밑이 놓일 자리를 준다. 놓아 보는 그림이 모두 거기 놓인다
    바닥, 벽, 먼 풍경처럼 이어 붙이는 것이면 --kind 배경 --size 192x192 --wrap xy|x|y|none. size는 되풀이되는 한 장의 크기, wrap은 이어지는 쪽이다. 크기는 --height 대신 --person 133(시안 속 사람의 키가 시안의 몇 점인가)으로 맞춰도 된다
        --box로 시안에서 그 재료가 잘 보이는 데를 오려 준다. --on 바닥은 카드에서 깔리는 자리의 이름(game.py add … back), --at "0,150"은 그림의 왼쪽 위가 올 화면의 자리, --layers "하늘,먼 산,가까운 산"은 먼 풍경의 겹(먼 것부터), --over 바닥.png는 이것보다 먼저 깔아 둘 새 그림
        문양, 깔개, 큰 금, 이끼 더미처럼 바닥에 납작하게 한 번 놓이는 것도 이것이다: --wrap none
    여러 물건이 늘어선 그림이면 --box x0 y0 x1 y1로 하나만, 풍경 속의 물건이면 --poly "120,40 150,38 …"로 둘레를 따라 오린다. 둘 다 시안 그림의 점이다. 자리는 모두 rule로 읽는다
python prep.py rule <작업 폴더> <그림> [--box x0 y0 x1 y1]
    그림에 자를 대어 brief/rule.png로 낸다. --box를 주면 그 자리만 크게. 게임 화면(game-card/stage_row.png)에도 쓴다
python prep.py zoom <작업 폴더> <이름> x0 y0 x1 y1
    그 자리를 크게 키워 점마다 칸을 그은 자. 머리와 얼굴처럼 한 점이 중요한 곳에 쓴다. look.py도 이 자리를 크게 견준다.
python prep.py marks <작업 폴더> [--box x0 y0 x1 y1]
    asset.json의 parts를 시안 위에 그려 brief/marks.png를 낸다. 자리를 제대로 읽었는지 눈으로 본다. --box를 주면 그 자리를 크게 marks_zoom.png로 낸다.
    brief/TASK.md 안의 자리 표도 새로 쓴다. 부위마다 시안에서 잰 색(어두운 곳, 중간, 밝은 곳)을 붙인다.
python prep.py sizes <작업 폴더> <시안 그림> --on "먼 산" --heights 90 120 150 [--box x0 y0 x1 y1] [--wrap xy|x|y|none] [--at "0,40"]
    배경에서만. 시안 조각을 여러 크기로 진짜 화면에 겹쳐 brief/sizes.png로 낸다. 시안에 크기를 견줄 사람이 없을 때 눈으로 정한다
python prep.py room <작업 폴더> a b c
    그리는 사람마다 쓸 폴더를 만든다. src/에 px.py의 사본과 빈 draw.py를 놓아, 이 폴더만 있으면 언제든 다시 그려진다.
"""
import argparse, colorsys, os, re, shutil, sys
sys.dont_write_bytecode = True
from asset import *


def label(m):
    """이어진 덩어리에 번호를 매긴다 (네 이웃)"""
    h, w = m.shape; L = np.where(m, np.arange(1, h * w + 1).reshape(h, w), 0)
    while 1:
        n = L.copy()
        for ax in (0, 1):
            for r in (1, -1):
                q = np.roll(L, r, ax)
                if ax == 0: q[0 if r == 1 else -1] = 0
                else: q[:, 0 if r == 1 else -1] = 0
                n = np.where(m, np.maximum(n, q), 0)
        # 줄과 칸을 따라 한 번에 멀리 퍼뜨린다
        for ax in (0, 1):
            for rev in (0, 1):
                a = np.moveaxis(n, ax, 0); a = a[::-1] if rev else a; run = np.zeros_like(a[0])
                for i in range(len(a)): run = np.where(a[i] > 0, np.maximum(run, a[i]), 0); a[i] = run
        if (n == L).all(): return L
        L = n


def cut(path, key='auto', box=None, poly=None):
    """바탕을 걷어 투명하게. 단색 바탕(자홍, 초록, 흰색 …)이면 그 색을 재서 뺀다. box는 그 자리만, poly는 둘레 안쪽만 남긴다"""
    im = Image.open(path)
    if poly: t = Image.new('L', im.size); ImageDraw.Draw(t).polygon(poly, fill=255); im = im.convert('RGBA'); im.putalpha(ImageChops.multiply(im.getchannel('A'), t)); return im.crop(t.getbbox()), '둘레를 따라 오렸다'
    e = np.asarray(im.convert('RGB'), float); e = np.concatenate([e[:4].reshape(-1, 3), e[-4:].reshape(-1, 3), e[:, :4].reshape(-1, 3), e[:, -4:].reshape(-1, 3)]); im = im.crop(box) if box else im   # 바탕색은 온 그림의 가장자리에서 잰다
    if im.mode in ('RGBA', 'LA', 'P') and (key == 'none' or np.asarray(im.convert('RGBA'))[..., 3].min() < 8): return im.convert('RGBA'), '이미 투명'
    a = np.asarray(im.convert('RGB'), float)
    if key == 'none': return im.convert('RGBA'), '그대로'
    k = np.median(e, 0) if key == 'auto' else np.array([int(key.strip('#')[i:i + 2], 16) for i in (0, 2, 4)], float)
    if key == 'auto' and (np.abs(e - k).max(1) > 40).mean() > .25: sys.exit('바탕이 한 가지 색이 아니다. --poly로 둘레를 따라 오리거나(자리는 prep.py rule), 몸만 남긴 투명 PNG를 만들어 --key none으로 넣는다')
    sat = k.max() - k.min()
    if sat > 120:   # 진한 단색: 그 색으로 물든 정도를 재어 가장자리까지 깨끗하게 뺀다
        hi, lo = k > k.mean(), k <= k.mean(); m = np.clip((a[..., hi].min(-1) - a[..., lo].max(-1) - 26) / (sat - 105), 0, 1)
        if hi.sum() == 2: p, q = np.where(hi)[0]; m[np.abs(a[..., p] - a[..., q]) > 70] = 0
    else: m = np.clip(1 - (np.sqrt(((a - k) ** 2).sum(-1)) - 14) / 34, 0, 1)
    al = 1 - m; al[al < .12] = 0; al = np.where(al > .9, 1, al)
    if sat <= 120:  # 옅은 바탕: 몸 안의 비슷한 색은 바탕이 아니다. 가장자리에서 이어진 곳만 뺀다
        L = label(al < .5); edge = np.unique(np.concatenate([L[0], L[-1], L[:, 0], L[:, -1]])); al = np.where((al < 1) & ~np.isin(L, edge[edge > 0]) & (al < .5), 1, al)
    s = 4; q = al[:al.shape[0] // s * s, :al.shape[1] // s * s].reshape(al.shape[0] // s, s, -1, s).mean((1, 3)) > .3; L = label(q); v, n = np.unique(L[L > 0], return_counts=True)
    keep = np.isin(L, v[n >= n.max() * .02]); K = np.pad(keep, 1); K = (K[1:-1, 1:-1] | K[:-2, 1:-1] | K[2:, 1:-1] | K[1:-1, :-2] | K[1:-1, 2:]).repeat(s, 0).repeat(s, 1); K = np.pad(K, ((0, al.shape[0] - K.shape[0]), (0, al.shape[1] - K.shape[1])), 'edge'); al = al * K
    t = np.clip(al, .2, 1)[..., None]; c = np.clip((a - (1 - t) * k) / t, 0, 255)
    if sat > 120:   # 가장자리와 가는 가지에 묻은 바탕색을 뺀다
        n = max(4, round(al.shape[0] / 110)); e = al < .5
        for i in range(n): e = e | np.pad(e, 1)[2:, 1:-1] | np.pad(e, 1)[:-2, 1:-1] | np.pad(e, 1)[1:-1, 2:] | np.pad(e, 1)[1:-1, :-2]
        sp = np.where(e, np.clip(c[..., hi].min(-1) - c[..., lo].max(-1), 0, None), 0); c[..., hi] -= sp[..., None] * .9
    return Image.fromarray(np.dstack([c, al * 255]).astype(np.uint8), 'RGBA'), '바탕색 #%02x%02x%02x를 뺐다' % tuple(int(v) for v in k)


def contacts(m, frac=.1):
    """바닥에 닿은 자리들: (왼쪽, 오른쪽, 맨 아래)"""
    H, W = m.shape; ys = np.where(m.any(1))[0]; low = ys.max() - (ys.max() - ys.min()) * frac; b = np.where(m.any(0), H - 1 - np.argmax(m[::-1], 0), -1); o = []; run = None
    for x in range(W + 1):
        y = b[x] if x < W else -1
        if y >= low: run = [x, x, y] if run is None else [run[0], x, max(run[2], y)]
        elif run: o.append(run); run = None
    return [r for r in o if r[1] - r[0] >= (ys.max() - ys.min()) * .025]


BODY = ('보는 쪽', '몸 비율')   # 카드에서 소품의 문서로는 옮기지 않는 칸


def fill(name, S, v):
    """문서의 빈 곳을 게임 카드로 채운다. {#이름}…{/이름}은 카드에 그것이 있을 때만 남긴다"""
    G = S.game; t = open(os.path.join(ART, name), encoding='utf-8').read(); rel = lambda p: os.path.relpath(p, S.brief).replace(os.sep, '/'); kind = S.get('kind'); skip = BODY + (('외곽선',) if S.back else ()) + (('빛',) if S.back and S.get('normal') else ()) if kind else (); li = lambda d: '\n'.join(f'- {k}: {x}' for k, x in d.items() if x and not blank(x) and k not in skip); R = {k: x for k, x in G.get('refs', {}).items() if x.get('kind') != '배경'}; U = {k: x for k, x in G.get('refs', {}).items() if k not in R} if S.back else {}; P = {k: x for k, x in G.get('palette', {}).items() if (k == '배경') == S.back}
    face = any(q in k for k in S.keep for q in ('표정', '얼굴', '인상')); ask = {**start()['keep'], **start()['props']['keep'], **start()['backs']['keep'], **G.keep, **(G.of('keep', kind) if kind else {})}; tail = lambda k: f' 전체는 너비÷높이 {v["비율"]}이다.' if measured([k])[:1] == ['비율'] else ''
    if G.themed or R or U: theme = (li(G.get('theme', {})) or '글로는 아직 적지 않았다. 아래 기준 그림의 화풍을 따른다.') + ('\n\n색표(기준 그림에서 뽑은 색. 어두운 색부터). 시안의 색이 여기 있으면 이 색을 쓰고, 없으면 같은 방식으로 새로 만든다(그늘이 기우는 색, 단계 사이의 차이).\n\n' + '\n'.join(f'- {k}: {x}' for k, x in P.items()) if P else '')
    else: theme = '아직 정해지지 않았다. **방향으로 받은 화풍을 따른다.** 외곽선, 명암의 단계, 색조, 점과 결, 묘사의 양을 어떻게 정했는지 notes.md에 적는다. 고른 그림이 이 게임의 기준이 된다.'
    if S.back: import lay
    big = S.wrap == 'xy' and lay.covers(G, S.get('on'), S.W, S.H)
    v = {**v, '게임': f'〈{G.get("name")}〉에 들어갈 그림이다. ' if G.get('name') else '', '지킬 것': '\n'.join(f'{i}. **{k}.** [{ask.get(k, "시안에 보이는 그대로")}]{tail(k)}' for i, k in enumerate(S.keep, 1)), '바꿔도': G.of('free', kind), '바꾸는 것': '비율, 생김새, 재질, 상징물, 색까지 모두. 하는 일은 그대로 둔다.' if S.prop else '비율, 자세, 몸의 생김새, 걸친 것, 상징물, 색까지 모두.', '매달림': f'{S.get("hang", 0):g}', '테마': theme, '완성도': li({k: x for k, x in G.quality.items() if R or '기준 그림' not in x}), '규칙': li({k: x for k, x in G.get('rules', {}).items() if k.split(' ')[0] != '배경' or S.back and k in ('배경', '배경 ' + str(S.get('on')))}), '색': G.get('colors', 60), '게임 빛': tone(lay.tint(S) if S.back else G.tint()), '배경 완성도': li(G.of('quality', '배경')) if S.back else '',
         '한 점씩': '[눈썹, 윗눈꺼풀, 눈, 코끝, 입의 자리를 점으로 적는다. 눈과 입의 양 끝이 가운데보다 높은가 낮은가, 비워 둘 면은 어디인가]' if face else '[한 점만 달라져도 다른 물건이 되는 자리를 점으로 적는다: 불창의 모서리, 손잡이, 지붕 끝, 문양]' if S.prop else '[한 점만 달라져도 뜻이 바뀌는 자리를 점으로 적는다: 눈, 무기의 날, 문양]',
         '기준': (f'- `{rel(os.path.join(G.dir, "theme.png"))}` 이 게임에서 사람이 확정한 그림({", ".join(R)})을 게임 화면에 세운 것과 색표. 한 장씩은 ' + ', '.join(f'`{rel(os.path.join(G.dir, x["file"]))}`' for x in R.values()) + '. **화풍을 맞추려고 본다.** 외곽선, 명암의 단계, 색조, 결, 묘사의 양이 이 그림들과 같은 게임으로 보여야 한다. 생김새와 자세는 가져오지 않는다.\n') if R else ''}
    if U: v['기준'] += '- ' + ', '.join(f'`{rel(os.path.join(G.dir, x["file"]))}`' for x in U.values()) + f' 이 게임에서 사람이 확정한 배경({", ".join(U)}). 곁에 깔렸을 때 한 곳으로 보여야 한다. 색이 기우는 쪽과 점 찍는 방식을 여기에 맞춘다. 밝기, 명암의 단계, 묘사의 양은 같은 거리에 있는 것끼리만 맞춘다(먼 풍경은 일부러 옅게 그린 것이다).\n'
    for k, on in {'강약': any('강약' in q for q in G.quality), '소품': S.prop, '매달림': 'hang' in S.j, '디벨롭': S.get('track') != '탐색', '탐색': S.get('track') == '탐색', '겹': bool(S.get('layers')), '높낮이': bool(S.get('normal')), '되풀이': bool(S.wrap) and not big, '큰 장': big}.items(): t = re.sub(r'\{#%s\}\n(.*?)\{/%s\}\n' % (k, k), lambda m: '\n' + m[1].strip('\n') + '\n' if on else '', t, flags=re.S)
    for k, x in v.items(): t = t.replace('{' + k + '}', str(x))
    return t


def points(t, k, what, least=1):
    """명령 줄의 "x,y x,y …"를 자리들로"""
    try: L = [tuple(float(v) for v in p.split(',')) for p in (t or '').split()]
    except ValueError: L = [()]
    if t and (len(L) < least or {len(p) for p in L} != {2}): sys.exit(f'{k} "x,y x,y …"처럼 {what} 적는다. 자리는 prep.py rule로 읽는다')
    return L or None


def new(a):
    os.makedirs(os.path.join(a.dir, 'brief'), exist_ok=True); p = os.path.join(a.dir, 'asset.json'); card = Game(a.dir)
    if os.path.exists(p) and not a.force: sys.exit(f'{p}이 이미 있다. 자리까지 새로 정하려면 --force')
    poly, spots = points(a.poly, '--poly는', '둘레를 따라 스무 점쯤', 3), [[round(v) for v in p] for p in points(a.at, '--at은', '게임 화면에서 놓일 자리를 하나에서 셋') or []]
    if a.kind == '배경': import lay; return lay.new(a, card, cut, fill, poly, points(a.at, '--at은', '그림의 왼쪽 위가 올 화면의 자리를 하나'))
    if not a.height: sys.exit('--height로 시안 속 몸의 맨 위에서 맨 아래까지가 게임에서 몇 점인지 준다')
    if any(not (0 <= x < card.W and 0 < y < card.H) for x, y in spots): sys.exit(f'--at의 자리가 게임 화면({card.W}x{card.H}) 밖이다: {a.at}')
    d, how = cut(a.concept, a.key, a.box, poly); d.save(os.path.join(a.dir, 'brief', 'design_cut.png')); src = os.path.join(a.dir, 'brief', 'concept' + ('.png' if a.box or poly else os.path.splitext(a.concept)[1])); hang = a.hang is not None
    if poly: x, y = zip(*poly); Image.open(a.concept).convert('RGB').crop((int(min(x)), int(min(y)), int(max(x)) + 1, int(max(y)) + 1)).save(src)
    elif a.box: Image.open(a.concept).convert('RGB').crop(a.box).save(src)
    elif os.path.abspath(a.concept) != os.path.abspath(src): shutil.copyfile(a.concept, src)
    m = np.asarray(d)[..., 3] > 127; ys, xs = np.where(m); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; sc = round(a.height / (y1 - y0), 5)
    C = [] if hang else contacts(m); T = os.path.join(a.dir, 'brief', 'TASK.md'); free = a.track == '탐색'; G = 10; ex = []; drop = [t.strip() for t in (a.not_feet or '').split(',') if t.strip()]
    def lay():
        """발밑 가운데를 정하고 캔버스를 잡는다"""
        fx = (C[0][0] + C[-1][1] + 1) / 2 if C else (x0 + x1) / 2; fy = float(np.mean([c[2] for c in C])) if C else y1
        half = int(np.ceil(max(fx - x0, x1 - fx, (y1 - y0) * .7 if free else 0) * sc / 8 + G / 8)) * 8; top = int(np.ceil((fy - y0) * sc + (a.height * .3 if free else 0))) + G; bot = int(np.ceil((y1 - fy) * sc)) + G; H = int(np.ceil((top + bot) / 8)) * 8
        j = {'name': a.name or os.path.basename(os.path.abspath(a.dir)), 'track': a.track, **({'kind': a.kind} if a.kind else {}), 'concept': 'brief/' + os.path.basename(src), 'height': a.height, 'canvas': [half * 2, H], 'foot': [half, H - bot + round(a.hang or 0)], **({'hang': a.hang} if hang else {}), **({'spots': spots} if spots else {}), 'scale': sc, 'offset': [round(half - fx * sc, 2), round(H - bot - fy * sc, 2)],
             **({} if free else {'keep': a.keep.replace(', ', ',').split(',') if a.keep else list(card.of('keep', a.kind))}), 'strong': [], 'ratio': {}, 'ground': {}, 'zooms': {}, 'parts': {}}
        open(p, 'w', encoding='utf-8').write(dump(j)); S = Asset(a.dir); q = S.small()[1] > .5; n = 0
        for c in [] if hang else contacts(q):
            u = [(v - S.ox) / sc for v in (c[0], c[1] + 1)]
            if any(u[0] < e[1] and u[1] > e[0] for e in ex): continue
            n += 1; S.j['ground'][f'바닥 {n}'] = [int(c[0]), int(c[1]) + 1, int(c[2]) + 1]
        return S, q
    S, q = lay()
    if drop:   # 처음에 찍혀 나온 이름으로 발이 아닌 것을 빼고 다시 잡는다
        ex = [[(v - S.ox) / sc for v in S.j['ground'][k][:2]] for k in drop if k in S.j['ground']]; C = [c for c in C if not any(c[0] < e[1] and c[1] > e[0] for e in ex)] or C; S, q = lay()
    S.save(); z = max(3, min(7, 1440 // max(S.W, S.H))); b = (0, 0, S.W, S.H); S.place(b, z).save(os.path.join(S.brief, 'design.png')); grid(S.place(b, z), b, z).save(os.path.join(S.brief, 'design_grid.png'))
    ys, xs = np.where(q); w, h = xs.max() + 1 - xs.min(), ys.max() + 1 - ys.min()
    if not os.path.exists(T) or a.force:
        open(T, 'w', encoding='utf-8').write(fill('TASK_explore.md' if free else 'TASK.md', S, {'이름': S.j['name'], 'W': S.W, 'H': S.H, 'fx': S.foot[0], 'fy': S.foot[1], '키': f'{a.height:g}', '비율': f'{w / h:.2f}'}))
    E = [k for q in ('rules', 'theme') for k, v in card.get(q, {}).items() if blank(v) and not (S.prop and k in BODY)]
    if E: print('게임 카드에 비어 있는 것(문서에서 빠졌다. 채우고 --force로 다시 만들거나 문서에 적는다):', ', '.join(E))
    print(f'{how}. 캔버스 {S.W}x{S.H}, 발밑 가운데 {tuple(S.foot)}, 시안 1점 = 게임 {sc}점'); print(f'몸이 차지한 자리 x {xs.min()}~{xs.max() + 1}, y {ys.min()}~{ys.max() + 1}. 너비÷높이 {w / h:.2f}')
    print(f'바닥에서 {a.hang:g}점 위에 매달린다. 발밑 자리는 그 아래 바닥이라 캔버스 밖일 수 있다' if hang else f'바닥에 닿은 자리(왼쪽, 오른쪽, 바닥 y). 발이 아닌 것이 섞였으면 --not-feet로 빼고 다시 만든다: {S.j["ground"]}'); print('brief/design.png를 눈으로 보고 brief/TASK.md의 빈 곳을 채운다' if a.track == '탐색' else f'brief/design.png와 brief/design_grid.png({z}배)를 눈으로 보고 부위의 자리를 읽어 asset.json의 parts에 적는다. 그다음 prep.py marks')


def rule(a):
    """그림에 자를 대어, 오려 낼 자리나 놓일 자리를 그 그림의 점으로 읽게 한다"""
    im = Image.open(a.pic).convert('RGB'); b = tuple(a.box) if a.box else (0, 0, *im.size); z = max(1, min(10, 1500 // (b[2] - b[0]), 1100 // (b[3] - b[1]))); s = next(k for k in (5, 10, 20, 50, 100) if k * z >= 45 or k == 100)
    os.makedirs(os.path.join(a.dir, 'brief'), exist_ok=True); f = os.path.join(a.dir, 'brief', f'rule_{b[0]}_{b[1]}.png' if a.box else 'rule.png'); grid(up(im.crop(b), z), b, z, s).save(f); print(f, f'{z}배, 줄 하나가 그림의 {s}점')


def sizes(a): import lay; lay.sizes(a, Game(a.dir), cut)


def zoom(a):
    S = Asset(a.dir); b = tuple(a.box); z = max(4, min(40, 1400 // max(b[2] - b[0], b[3] - b[1]))); f = os.path.join(S.brief, f'{a.name}_grid.png')
    grid(S.place(b, z), b, z, 5 if z >= 10 else 10, z >= 8).save(f); S.j.setdefault('zooms', {})[a.name] = list(b); S.save(); print(f, f'{z}배')


def tones(S, name):
    """시안에서 잰 그 부위의 어두운 곳, 중간, 밝은 곳의 색"""
    m = S.mask(name).repeat(4, 0).repeat(4, 1); a = np.asarray(S.warp((0, 0, S.W, S.H), 4), float); m &= a[..., 3] > 250
    if m.sum() < 160: return ''
    c = a[m][:, :3]; l = c @ [.299, .587, .114]; q = np.percentile(l, [6, 26, 40, 60, 78, 95]); return '  ' + ' '.join('#%02x%02x%02x' % tuple(int(v) for v in np.median(c[(l >= q[i]) & (l <= q[i + 1])], 0)) for i in (0, 2, 4))


def table(S): return '\n'.join(f'- {k}: ' + ' '.join(f'({round(x, 1):g},{round(y, 1):g})' for x, y in p) + (tones(S, k) if len(p) > 2 else '') for k, p in S.parts.items())


def marks(a):
    S = Asset(a.dir)
    if not S.parts: sys.exit('asset.json의 parts가 비어 있다')
    if S.back: import lay
    B = tuple(a.box) if a.box else lay.crop(S, 9999, 9999) if S.back else (0, 0, S.W, S.H); z = max(3, min(30 if a.box else 7, 1440 // max(B[2] - B[0], B[3] - B[1]))); im = S.place(B, z).convert('RGBA'); t = Image.new('RGBA', im.size); d = ImageDraw.Draw(t); q = S.small()[1] > .5; ft = font(15)[0]; bad = []
    for i, (k, p) in enumerate(S.parts.items()):
        c = tuple(int(v * 255) for v in colorsys.hsv_to_rgb(i * .381966 % 1, .75, 1)); s = [((x - B[0]) * z, (y - B[1]) * z) for x, y in p]
        if len(s) > 2: d.polygon(s, fill=c + (50,)); d.line(s + s[:1], fill=c + (255,), width=2)
        elif len(s) == 2: d.line(s, fill=c + (255,), width=3)
        for x, y in s: d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=c + (255,))
        x, y = np.mean(s, 0); e = np.array(s); w = e.max(0) - e.min(0); x, y = (x, y) if min(w) > 26 else (e.max(0)[0] + 13, e.min(0)[1] - 7)   # 작은 자리는 번호를 옆에 적는다
        d.text((x, y), str(i + 1), fill=(255, 255, 255, 255), font=ft, anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0, 255)); m = S.mask(k)
        if m.sum() > 60 and (m & q).sum() < m.sum() * .6: bad.append(k)
    im.alpha_composite(t); im.convert('RGB').save(os.path.join(S.brief, 'marks_zoom.png' if a.box else 'marks.png')); print('\n'.join(f'{i + 1} {k}' for i, k in enumerate(S.parts)))
    miss = [n for v in S.get('ratio', {}).values() for n in v if n not in S.parts] + [n for n in S.get('strong', []) if n not in S.parts and n not in S.get('ratio', {})]
    if bad: print('몸 밖으로 많이 나간 자리(다시 읽는다):', ', '.join(bad))
    if miss: print('parts에 없는 이름:', ', '.join(miss))
    T = os.path.join(S.brief, 'TASK.md')
    if os.path.exists(T):
        s = open(T, encoding='utf-8').read(); n = re.sub(r'(<!-- 자리 표 -->).*?(<!-- 끝 -->)', lambda m: m[1] + '\n' + table(S) + '\n' + m[2], s, flags=re.S)
        if '<!-- 자리 표 -->' in s: open(T, 'w', encoding='utf-8').write(n); print('TASK.md의 자리 표를 새로 썼다')
    print(f'brief/{"marks_zoom" if a.box else "marks"}.png를 열어 자리가 시안과 맞는지 본다')


def room(a):
    S = Asset(a.dir); order = '바탕, 큰 조각, 이음매, 낡음, 상징 무늬, 높낮이' if S.back else '먼 면, 몸통, 윗면, 앞에 붙은 것, 상징물, 외곽선' if S.prop else '먼 팔다리, 몸통, 가까운 다리, 머리, 가까운 팔, 얼굴, 상징물'; line = S.game.get('palette', {}).get('외곽선', ''); line = line if line.startswith('#') else '#120c17'
    for n in a.names:
        d = os.path.join(S.dir, n, 'src'); os.makedirs(d, exist_ok=True); shutil.copyfile(os.path.join(HERE, 'px.py'), os.path.join(d, 'px.py')); f = os.path.join(d, 'draw.py')
        board = f"""PAL = {{'k': '{line}'}}                    # 색표 하나를 모든 겹이 함께 쓴다
L = {{n: Board(PAL) for n in {tuple(S.get('layers'))}}}      # 먼 것부터. L['{S.get('layers')[0]}'].fill(…)처럼 겹마다 끝까지 그린다

stack(L)""" if S.back and S.get('layers') else f"""B = Board({{'k': '{line}'}})
# 뒤에서 앞으로: {order}

B.save()"""
        if not os.path.exists(f): open(f, 'w', encoding='utf-8').write(f"""\"\"\"{S.get('name')} ({n})\"\"\"
import sys; sys.dont_write_bytecode = True
from px import *          # 곁에 둔 사본. 플러그인이 어디에 있든 이 폴더만으로 다시 그려진다

{board}
""")
        print(os.path.join(S.dir, n), '(src/draw.py에 그린다)')


if __name__ == '__main__':
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = P.add_subparsers(dest='cmd', required=True)
    q = s.add_parser('new'); q.add_argument('dir'); q.add_argument('concept'); q.add_argument('--height', type=float); q.add_argument('--person', type=float); q.add_argument('--size'); q.add_argument('--wrap', choices=['xy', 'x', 'y', 'none']); q.add_argument('--on'); q.add_argument('--layers'); q.add_argument('--over', nargs='+'); q.add_argument('--name'); q.add_argument('--track', choices=['디벨롭', '탐색'], default='디벨롭'); q.add_argument('--key', default='auto'); q.add_argument('--not-feet'); q.add_argument('--kind', choices=['소품', '배경']); q.add_argument('--hang', type=float); q.add_argument('--at'); q.add_argument('--box', type=int, nargs=4); q.add_argument('--poly'); q.add_argument('--keep', help='이 그림에서만 다르게 지킬 것. 중요한 것부터 쉼표로: "실루엣,무기,색의 무게"'); q.add_argument('--force', action='store_true')
    q = s.add_parser('rule'); q.add_argument('dir'); q.add_argument('pic'); q.add_argument('--box', type=int, nargs=4)
    q = s.add_parser('sizes'); q.add_argument('dir'); q.add_argument('concept'); q.add_argument('--on', required=True); q.add_argument('--heights', type=float, nargs='+', required=True); q.add_argument('--box', type=int, nargs=4); q.add_argument('--wrap', choices=['xy', 'x', 'y', 'none']); q.add_argument('--at')
    q = s.add_parser('room'); q.add_argument('dir'); q.add_argument('names', nargs='+')
    q = s.add_parser('zoom'); q.add_argument('dir'); q.add_argument('name'); q.add_argument('box', type=int, nargs=4)
    q = s.add_parser('marks'); q.add_argument('dir'); q.add_argument('--box', type=int, nargs=4); a = P.parse_args(argv()); {'new': new, 'rule': rule, 'sizes': sizes, 'zoom': zoom, 'marks': marks, 'room': room}[a.cmd](a)
