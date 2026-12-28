"""작업 폴더의 설정(asset.json)과 게임 카드(game-card/card.json)를 읽고, 시안을 게임 점에 맞춰 놓는 셈. 다른 도구가 불러 쓴다.

시안 그림의 점 (x, y)는 게임의 (x*scale + ox, y*scale + oy)에 온다. 자리는 모두 게임 점으로 적는다.
"""
import json, os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

try: import signal; signal.signal(signal.SIGPIPE, signal.SIG_DFL)   # | head로 끊어도 조용히 끝난다
except (AttributeError, ValueError): pass

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, '..', 'assets')


def found(d, p):
    """그림의 길. 지금 있는 폴더에 없으면 d에서부터 찾는다"""
    return p if os.path.exists(p) else os.path.join(d, p)


def climb(d, test):
    """d에서 위로 올라가며 test가 답을 주는 첫 폴더를 찾는다"""
    p = os.path.abspath(d)
    while 1:
        r = test(p); q = os.path.dirname(p)
        if r or q == p: return r
        p = q


def find(d):
    r = climb(d, lambda p: p if os.path.exists(os.path.join(p, 'asset.json')) else None)
    return r or sys.exit(f'asset.json을 찾지 못했다: {d}. 먼저 prep.py new로 작업 폴더를 만든다')


def rgb(s): s = s.strip('#'); return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


MEASURE = {'비율': ('비율', '등신'), '윤곽': ('비율', '등신', '윤곽', '실루엣'), '색': ('색', '밝기', '명암')}   # 자동으로 잴 수 있는 것과, 목록에 이 낱말이 있으면 켠다. 자세는 눈으로 본다(비율을 바꿔도 되면 윤곽으로는 알 수 없다)


def measured(names): return [k for k, w in MEASURE.items() if any(q in n for n in names for q in w)]
def blank(v): return '[' in str(v)
def argv(): return [' ' + v if v[:1] == '-' and v[1:2].isdigit() and ',' in v else v for v in sys.argv[1:]]   # "-120,0" 같은 자리가 옵션으로 읽히지 않게


class Game:
    """게임 카드: 이 게임의 화면, 크기, 규칙, 아트 테마, 개발자가 중요하게 보는 것. 게임마다 하나이고, 작업 폴더들 옆의 game-card/에 있다"""
    def __init__(s, d):
        r = climb(d, lambda p: next((q for q in (os.path.join(p, 'game-card'), p) if os.path.exists(os.path.join(q, 'card.json'))), None))
        if not r: sys.exit(f'게임 카드(game-card/card.json)를 찾지 못했다: {d}. 먼저 game.py new로 그림 폴더에 만든다 (references/game.md)')
        s.dir = r; s.path = os.path.join(r, 'card.json'); s.j = json.load(open(s.path, encoding='utf-8')); s._s = {}; q = s.stage['row']; s.H, s.W = s.scene('row')[0].shape[:2]
        s.y = q['y']; s.x0, s.x1 = q.get('span', (0, s.W)); s.mid, s.w = (s.x0 + s.x1) // 2, s.x1 - s.x0; s.at = q.get('light_x', s.mid); s.hero = s.get('hero', 40); s.k = max(1, round(s.H / 135)); s.name_y = q.get('label_y', min(s.y + 43, s.H - 19 * s.k)); s.zoom = s.get('zoom') or max(2, round(2040 / s.W)); s.bg = rgb(s.get('behind', '#23263e')); s.spot = s.at, s.y   # spot: 그림 하나를 놓고 볼 자리

    @property
    def stage(s): return s.j['stage']
    @property
    def keep(s): return s.of('keep')
    @property
    def quality(s): return s.get('quality') or start()['quality']
    @property
    def themed(s): return any(v and not blank(v) for v in s.get('theme', {}).values())
    def get(s, k, d=None): return s.j.get(k, d)
    def of(s, k, kind=None):
        """지킬 것(keep)과 바꿔도 되는 것(free). 소품은 카드의 props에서, 배경은 backs에서, 거기 없으면 start.json의 처음 목록에서 온다"""
        q = {'소품': 'props', '배경': 'backs'}.get(kind); return (s.get(q, {}).get(k) or start()[q][k]) if q else s.get(k) or start()[k]
    def save(s):
        with open(s.path, 'w', encoding='utf-8') as f: f.write(dump(s.j))

    def body(s):
        """곁에 세울 주인공: (그림, 발밑). game.py hero로 넣은 것이 없으면 키만 맞춘 잿빛 그림자"""
        p = os.path.join(s.dir, 'hero.png')
        if os.path.exists(p): im = Image.open(p).convert('RGBA')
        else: im = Image.new('RGBA', (s.hero, s.hero)); standin(im, s.hero / 2, s.hero, s.hero, (176, 182, 200, 255))
        return im, sole(im)

    def refs(s):
        """기준 그림: (이름, 그림, 발밑, 카드에 적힌 것). 이어 붙이는 배경은 세울 수 없으니 뺀다"""
        return [(k, Image.open(os.path.join(s.dir, v['file'])).convert('RGBA'), v['foot'], v) for k, v in s.get('refs', {}).items() if v.get('kind') != '배경']

    def scene(s, n):
        """(화면, 그림에 곱하는 빛, 그림 앞에 더해지는 것). 빛 판이 없으면 빛을 입히지 않는다"""
        if n not in s._s:
            q = s.stage[n]; op = lambda f: np.asarray(Image.open(os.path.join(s.dir, f)).convert('RGB'), float); e = op(q['image']); h = e.shape[0]; l = op(q['light']) if q.get('light') else None; s._s[n] = (e, np.ones_like(e), np.zeros_like(e)) if l is None else (e, l[:h] / 255, l[h:])
        return s._s[n]

    def back(s, n=None):
        """배경이 깔리는 자리: (깔기 전의 화면, 곱하는 빛, 더해지는 것, 깔리는 곳). 카드에 그 자리가 없으면 화면 온 데. 지금 그림을 뺀 화면(bare)이 있으면 그 위에 깐다"""
        n = n if n in s.stage else 'row'; q = s.stage[n]; E, M, A = s.scene(n); K = np.ones(E.shape[:2], bool)
        if q.get('area'): t = Image.new('L', K.shape[::-1]); ImageDraw.Draw(t).polygon([tuple(p) for p in q['area']], fill=255); K = np.asarray(t) > 0
        elif q.get('back') and q.get('light'): K = M.max(-1) > .03
        if q.get('bare'): E = np.asarray(Image.open(os.path.join(s.dir, q['bare'])).convert('RGB'), float)
        return E, M, A, K

    def tint(s):
        """그림이 서는 자리에서 게임이 색을 몇 배로 바꾸는가"""
        M = s.scene('row')[1]; x, y = s.spot; return M[max(0, y - s.hero):y, max(0, x - 12):x + 12].mean((0, 1))

    def patch(s, w, h):
        """화면에서 w x h만큼. 그림을 얹어 볼 바탕"""
        im = Image.fromarray(s.scene('row')[0].astype(np.uint8)); x, y = s.spot; x = max(0, x - (w + 1) // 2); y = max(0, y + 18 - h)
        c = im.crop((x, y, min(im.width, x + w), min(im.height, y + h))); o = Image.new('RGB', (w, h), s.bg); o.paste(c, (0, 0)); return o


def sole(im):
    """발밑: 그림 맨 아래 몇 줄의 가운데와 바닥"""
    m = np.asarray(im)[..., 3] > 127; y = int(np.where(m.any(1))[0].max()); x = np.where(m[y - max(2, im.height // 12):].any(0))[0]; return [int((x.min() + x.max() + 1) // 2), y + 1]


def standin(im, x, y, h, c):
    """주인공이 설 자리의 그림자"""
    d = ImageDraw.Draw(im); w = h * .36; d.ellipse((x - h * .11, y - h, x + h * .11, y - h * .76), fill=c); d.polygon([(x - w * .3, y - h * .76), (x + w * .3, y - h * .76), (x + w * .5, y - 1), (x - w * .5, y - 1)], fill=c)


def start(): return json.load(open(os.path.join(ART, 'start.json'), encoding='utf-8'))
def tone(t): return '그린 색 그대로 보인다' if abs(t - 1).max() < .03 else '서 있는 자리에서 빨강 {:.2f}배, 초록 {:.2f}배, 파랑 {:.2f}배로 보인다'.format(*t)


class Asset:
    def __init__(s, d):
        s.dir = find(d); s.path = os.path.join(s.dir, 'asset.json'); s.j = json.load(open(s.path, encoding='utf-8')); s.game = Game(os.path.join(s.dir, s.j.get('card', '')))
        s.W, s.H = s.j['canvas']; s.foot = s.j['foot']; s.sc = s.j['scale']; s.ox, s.oy = s.j['offset']; s.bg = s.game.bg
        s.parts = {k: v for k, v in s.j.get('parts', {}).items()}; s.brief = os.path.join(s.dir, 'brief'); s._cut = None
        if s.get('spots'): s.game.spot = tuple(s.j['spots'][0])   # 놓일 자리가 정해진 소품

    def get(s, k, d=None): return s.j.get(k, d)
    @property
    def prop(s): return s.get('kind') == '소품'
    @property
    def back(s): return s.get('kind') == '배경'
    @property
    def wrap(s): return s.get('wrap') or ''
    @property
    def at(s): return s.get('at', [0, 0])
    @property
    def keep(s): return s.get('keep') or list(s.game.of('keep', s.get('kind')))   # 이 그림에서 지킬 것의 이름. 위에서부터 중요하다
    def save(s):
        with open(s.path, 'w', encoding='utf-8') as f: f.write(dump(s.j))

    @property
    def cut(s):
        if s._cut is None: s._cut = Image.open(os.path.join(s.brief, 'design_cut.png')).convert('RGBA')
        return s._cut

    def warp(s, box, z, k=1., at=(0, 0), move=(0, 0)):
        """시안을 box(게임 점)에 z배로 놓는다. at을 가운데로 k배 하고 move만큼 옮긴다"""
        x0, y0, x1, y1 = box; q = 1 / (z * k * s.sc)
        return s.cut.transform(((x1 - x0) * z, (y1 - y0) * z), Image.AFFINE, (q, 0, ((x0 - at[0] - move[0]) / k + at[0] - s.ox) / s.sc, 0, q, ((y0 - at[1] - move[1]) / k + at[1] - s.oy) / s.sc), Image.BICUBIC)

    def place(s, box, z):
        a = s.warp(box, z); o = Image.new('RGBA', a.size, s.bg + (255,)); o.alpha_composite(a); return o.convert('RGB')

    def small(s, k=1., at=(0, 0), z=4):
        """시안을 게임 점 하나하나의 평균 색으로. (색, 채워진 정도)"""
        a = np.asarray(s.warp((0, 0, s.W, s.H), z, k, at), float).reshape(s.H, z, s.W, z, 4); al = a[..., 3:] / 255
        return (a[..., :3] * al + np.array(s.bg, float) * (1 - al)).mean((1, 3)), al.mean((1, 3))[..., 0]

    def mask(s, name):
        """부위의 자리. 점 둘이면 선, 하나면 점으로 본다"""
        p = [tuple(q) for q in s.parts[name]]; t = Image.new('L', (s.W, s.H)); d = ImageDraw.Draw(t)
        if len(p) > 2: d.polygon(p, fill=255)
        elif len(p) == 2: d.line(p, fill=255, width=2)
        else: d.point(p, fill=255)
        return np.asarray(t) > 0


def dump(j):
    """자리 목록은 한 줄로, 나머지는 읽기 좋게"""
    f = lambda v: json.dumps(v, ensure_ascii=False); o = []
    for k, v in j.items():
        if isinstance(v, dict) and v: o.append(f'  {f(k)}: {{\n' + ',\n'.join(f'    {f(a)}: {f(b)}' for a, b in v.items()) + '\n  }')
        else: o.append(f'  {f(k)}: {f(v)}')
    return '{\n' + ',\n'.join(o) + '\n}\n'


def font(size):
    """한글이 있는 글꼴을 찾는다. 없으면 기본 글꼴"""
    for p in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf', '/System/Library/Fonts/AppleSDGothicNeo.ttc', 'C:/Windows/Fonts/malgunbd.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p, size), True
    try: return ImageFont.load_default(size), False
    except TypeError: return ImageFont.load_default(), False


def grid(im, box, z, step=10, fine=False, label=True):
    """게임 점의 자. step칸마다 굵은 줄과 숫자, fine이면 한 칸마다 옅은 줄"""
    x0, y0, x1, y1 = box; im = im.convert('RGB'); d = ImageDraw.Draw(im, 'RGBA'); fs = max(12, min(20, z * 2)); ft = font(fs)[0]
    if fine:
        for x in range(x0, x1 + 1): d.line(((x - x0) * z, 0, (x - x0) * z, im.height), fill=(255, 255, 255, 46))
        for y in range(y0, y1 + 1): d.line((0, (y - y0) * z, im.width, (y - y0) * z), fill=(255, 255, 255, 46))
    u = -(-x0 // step) * step; e = int(-(-(len(str(x1)) * fs * .62 + 6) // (step * z)))   # u: 맨 왼쪽 숫자. e: 숫자끼리 겹치지 않게 몇 줄마다 적는가
    for x in range(u, x1 + 1, step):
        d.line(((x - x0) * z, 0, (x - x0) * z, im.height), fill=(140, 220, 255, 120))
        if label and (x - u) // step % e == 0: d.text(((x - x0) * z + 3, 1), str(x), fill=(255, 240, 120, 255), font=ft, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    for y in range(-(-y0 // step) * step, y1 + 1, step):
        d.line((0, (y - y0) * z, im.width, (y - y0) * z), fill=(140, 220, 255, 120))
        hit = y != u and (y - y0) * z < fs * .8 and (u - x0) * z < len(str(y)) * fs * .6   # 모서리에서 가로 숫자와 겹친다. 한 줄 내리고, 한 칸마다 줄이 있으면 딴 줄의 숫자로 읽히니 적지 않는다
        if label and not (hit and fine): d.text((2, (y - y0) * z + 1 + (fs + 4) * hit), str(y), fill=(255, 240, 120, 255), font=ft, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    return im


def shade(m): return Image.fromarray(np.where(m[..., None], np.uint8([14, 10, 18]), np.uint8([150, 150, 165])).astype(np.uint8))   # 까만 그림자
def up(im, z): return im.resize((im.width * z, im.height * z), Image.NEAREST)


def side(*ims, gap=8):
    """나란히 붙인다"""
    o = Image.new('RGB', (sum(i.width for i in ims) + gap * (len(ims) - 1), max(i.height for i in ims)), (255, 255, 255)); x = 0
    for i in ims: o.paste(i, (x, 0)); x += i.width + gap
    return o


# ---------- 색 ----------
def lab(a):
    """Oklab x 100. 눈에 보이는 색 차이가 고르게 재어진다"""
    a = np.asarray(a, float) / 255; l = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    m = np.cbrt(np.clip(l @ np.array([[.4122214708, .2119034982, .0883024619], [.5363325363, .6806995451, .2817188376], [.0514459929, .1073969566, .6299787005]]), 0, None))
    return m @ np.array([[.2104542553, 1.9779984951, .0259040371], [.7936177850, -2.4285922050, .7827717662], [-.0040720468, .4505937099, -.8086757660]]) * 100


def blur(c, r):
    k = int(3 * r + 1); g = np.exp(-np.arange(-k, k + 1) ** 2 / (2 * r * r)); g /= g.sum()
    for ax in (0, 1):
        p = [(0, 0)] * c.ndim; p[ax] = (k, k); q = np.pad(c, p, 'edge'); c = sum(w * np.take(q, range(i, i + c.shape[ax]), ax) for i, w in enumerate(g))
    return c


def lum(c): return float(np.asarray(c, float) @ np.array([.299, .587, .114]))
