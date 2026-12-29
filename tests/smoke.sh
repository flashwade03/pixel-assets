#!/bin/bash
# 도구가 처음부터 끝까지 도는지 본다: 게임 등록 → 자와 문서 → 재기 → 맵에 세우기(배경은 깔고 불빛 비추기). 그림은 그 자리에서 만들어 쓴다.
# bash tests/smoke.sh [파이썬]      끝에 찍힌 폴더의 그림을 눈으로도 본다
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd); K="$R/plugins/pixel-assets/skills/concept-to-pixel/scripts"; P="${1:-python3} -B"; W=$(mktemp -d); cd "$W"
$P - <<'Q'
from PIL import Image, ImageDraw
i = Image.new('RGB', (320, 180), '#2a2f45'); d = ImageDraw.Draw(i); d.rectangle((0, 130, 320, 180), fill='#4a4458'); d.rectangle((200, 100, 320, 180), fill='#16324a'); i.save('screen.png')
for n, v in (('black', 0), ('white', 255)): p = i.copy(); ImageDraw.Draw(p).rectangle((0, 130, 199, 180), fill=(v, v, v)); p.save(n + '.png'); p = i.copy(); ImageDraw.Draw(p).rectangle((0, 0, 319, 129), fill=(v, v, v)); p.save('sky_' + n + '.png')
p = i.copy(); ImageDraw.Draw(p).polygon([(60, 129), (120, 50), (180, 129)], fill='#5c6490'); p.save('hill.png')
c = Image.new('RGB', (400, 500), '#ff00ff'); d = ImageDraw.Draw(c); d.polygon([(200, 40), (330, 170), (70, 170)], fill='#7a4a30'); d.rectangle((110, 170, 290, 420), fill='#c9b58a')
d.rectangle((160, 250, 240, 420), fill='#4a2c1c'); d.rectangle((90, 420, 310, 460), fill='#6b6f7c'); c.save('concept.png')
Q
$P "$K/game.py" new art --shot screen.png --zoom 1 --y 140 --hero 28 --view side --name 시험 > log.txt
for w in 인물 소품; do
  o=""; [ $w = 소품 ] && o="--kind 소품"
  $P "$K/prep.py" new art/$w concept.png $o --height 48 --name $w >> log.txt; $P "$K/prep.py" room art/$w a >> log.txt
  $P - art/$w <<'Q'
import json, os, sys
from PIL import Image
w = sys.argv[1]; j = json.load(open(w + '/asset.json', encoding='utf-8')); c = Image.open(w + '/brief/design_cut.png').convert('RGBA'); s = j['scale']
o = Image.new('RGBA', tuple(j['canvas'])); o.alpha_composite(c.resize((round(c.width * s), round(c.height * s)), 0), (round(j['offset'][0]), round(j['offset'][1])))
o.putalpha(o.split()[3].point(lambda v: 255 if v > 127 else 0)); os.makedirs(w + '/a/out', exist_ok=True); o.save(w + '/a/out/pic.png')
Q
  $P "$K/look.py" art/$w/a >> log.txt; $P "$K/stage.py" art/$w 가=a/out/pic.png --blind >> log.txt; $P "$K/stage.py" art/$w a=a/out/pic.png --judge >> log.txt
done
# 배경: 판을 떠 넣은 땅과 돌바닥(노멀맵까지), 자리만 적은 하늘(겹), 지금 언덕을 뺀 화면을 함께 준 산
$P "$K/game.py" add art back --name 땅 --shot screen.png --zoom 1 --black black.png --white white.png >> log.txt; $P "$K/game.py" add art back --name 하늘 --area "0,0 320,0 320,130 0,130" >> log.txt
$P "$K/game.py" add art back --name 언덕 --shot hill.png --bare screen.png --zoom 1 --black sky_black.png --white sky_white.png >> log.txt
$P -c "import json; p = 'art/game-card/card.json'; j = json.load(open(p, encoding='utf-8')); j['normal'] = '+y'; json.dump(j, open(p, 'w', encoding='utf-8'), ensure_ascii=False)"
$P "$K/prep.py" new art/땅 concept.png --kind 배경 --name 땅 --box 110 170 290 240 --height 50 --size 64x50 --wrap x --at "0,130" >> log.txt; $P "$K/prep.py" new art/먼산 concept.png --kind 배경 --name 먼산 --on 하늘 --height 130 --size 360x130 --wrap x --layers "하늘,산" --track 탐색 >> log.txt
$P "$K/prep.py" new art/산 concept.png --kind 배경 --name 산 --on 언덕 --height 130 --size 360x130 --wrap x --layers 산 --track 탐색 >> log.txt
$P "$K/prep.py" sizes art/마당 concept.png --on 땅 --heights 40 60 --box 110 170 290 240 >> log.txt; $P "$K/prep.py" new art/마당 concept.png --kind 배경 --name 마당 --on 땅 --box 110 170 290 240 --height 40 --size 96x64 --wrap xy >> log.txt
$P "$K/prep.py" new art/너른 concept.png --kind 배경 --name 너른 --on 땅 --box 110 170 290 240 --height 40 --size 320x64 --wrap xy >> log.txt; [ "$(grep -l "한 장이 화면보다 커서" art/*/brief/TASK.md)" = art/너른/brief/TASK.md ] || { echo "화면보다 큰 바닥의 문서가 다르다"; exit 1; }
for w in 땅 마당 먼산 산; do $P "$K/prep.py" room art/$w a >> log.txt; $P art/$w/a/src/draw.py >> log.txt; done
cat > art/땅/a/src/draw.py <<'Q'
from px import *
B = Board({'j': '#4a3a2c', 'b': '#a08a62', 'c': '#c9b58a'}); B.fill(box(0, 0, W, H), 'j')
for i, m in enumerate(courses(0, H, (8, 11), (12, 22))): B.fill(m, 'bc'[i % 3 == 0]); B.lift(m, 1.4); B.lean(m, (i % 3 - 1) * .08, 0)
assert sum(int(m.sum()) for m in courses(0, H, 4, [14, 6])) == 10 * 4 * (W - 6), '벽돌이 빈틈없이 들어차지 않았다'
B.save()
Q
cat > art/마당/a/src/draw.py <<'Q'
from px import *
B = Board({'k': '#120c17', 'j': '#4a3a2c', 'b': '#a08a62', 'c': '#c9b58a'}); T = slabs(24, 20); assert (sum(m.astype(int) for m in T) == 1).all() and 8 < len(T) < 40, '돌판이 겹쳤거나 비었다'
k = share(T, ['a', 'b', 'b', 'c']); assert len(k) == len(T) and abs(k.count('b') - len(T) / 2) < 3, '밝기의 몫이 다르다'
C = cells('10,2 40,6 74,0 22,26 58,30 88,26 8,48 42,50 72,46', flat=.8, rough=1.2); S = crack(C, '30,-8 36,4 44,16 60,22'); E = seams(S)
assert len(S) > len(C), '금이 판을 가르지 못했다'
for i, m in enumerate(S): B.fill(m, 'bc'[i % 3 == 0]); B.lift(m, 1.4)
a, w = along(E, '10,14 50,16'), along(E, '30,38 60,40', 6); assert not (a & ~E).any() and (w & ~E).any(), '금이 줄을 벗어났거나 틈이 벌어지지 않았다'
G = rift(S, 5, .7, 20); assert .4 < (G & E).sum() / E.sum() < .8 and (G & ~E).any() and .1 < blot(.2, 12).mean() < .3, '까만 줄의 몫이나 얼룩의 넓이가 어긋났다'
M = tufts(w | G, 3, 10); assert M.any() and not (M & ~grow(grow(w | G))).any(), '무더기가 벌어진 틈 곁에 앉지 않았다'
B.swap(blot(.2, 12), {'b': 'c'}); B.fill(E, 'j'); B.fill(a | w | G, 'k'); B.fill(M, 'c'); B.lift(E, -1.4); B.save()
Q
cat > art/먼산/a/src/draw.py <<'Q'
from px import *
a, b = Board({'n': '#1c2136', 'm': '#262c46'}), Board({'n': '#1c2136', 'm': '#353c5a'}); a.fill(box(0, 0, W, H), 'n'); a.fill(mesh(fade(20, H)), 'm'); b.fill(below('0,90 80,50 170,84 260,40 320,88'), 'm'); stack({'하늘': a, '산': b})
Q
cat > art/산/a/src/draw.py <<'Q'
from px import *
B = Board({'m': '#353c5a'}); B.fill(below('0,112 90,96 180,118 270,92'), 'm'); stack({'산': B})
Q
for w in 땅 마당 먼산 산; do $P art/$w/a/src/draw.py >> log.txt; $P "$K/look.py" art/$w/a >> log.txt; $P "$K/stage.py" art/$w 가=a/out/pic.png --blind >> log.txt; $P "$K/stage.py" art/$w a=a/out/pic.png --judge >> log.txt; done
$P "$K/look.py" art/마당/a --on 하늘 --step 1 >> log.txt; $P "$K/look.py" art/마당/a try 지금=art/마당/a/out/pic.png 앞=art/마당/a/look/step_1.png --box 10 10 50 40 --name 둘 >> log.txt
$P "$K/game.py" ref art 땅=땅/a/out/pic.png --kind 배경 >> log.txt
$P "$K/stage.py" art 땅=땅/a/out/pic.png 인물=인물/a/out/pic.png 소품=소품/a/out/pic.png --set >> log.txt
# 빛이 파란 밤이면 빛을 받은 뒤의 색도 시안과 견준다
$P -c "from PIL import Image; r, g, b = Image.open('white.png').convert('RGB').split(); Image.merge('RGB', (r.point(lambda v: v // 2), g.point(lambda v: v * 3 // 5), b)).save('night.png')"
$P "$K/game.py" add art back --name 땅 --shot screen.png --zoom 1 --black black.png --white night.png >> log.txt; $P "$K/look.py" art/마당/a >> log.txt; grep -q "^물듦 .*(파란 쪽)" log.txt || { echo "빛을 받은 뒤의 색을 견주지 않았다"; exit 1; }
grep -q "이음새" log.txt && { echo "이어 붙는 판이 끊겼다"; grep "이음새" log.txt; exit 1; }
for f in 인물/show/나란히.png 소품/show/나란히.png 소품/show/놓은_가.png 땅/a/look/light.png 땅/show/깐_가.png 땅/show/빛_가.png 마당/brief/sizes.png 마당/show/시안과_가.png 마당/a/look/둘_game.png 먼산/a/look/repeat.png 먼산/show/깐_가_옮긴.png show/한벌.png; do [ -s "art/$f" ] || { echo "없음: $f"; exit 1; }; done
$P -c "from PIL import Image; a, b = (Image.open(f'art/산/show/깐_{k}.png').convert('RGB') for k in ('가', '지금')); z = a.width // 320; assert a.getpixel((120 * z, 70 * z)) == (42, 47, 69) and b.getpixel((120 * z, 70 * z)) == (92, 100, 144), '새 산 뒤에 옛 언덕이 남았다'"
if command -v claude > /dev/null; then claude plugin validate "$R" > validate.txt 2>&1 || { cat validate.txt; exit 1; }; fi
echo "통과. 그림: $W/art"
