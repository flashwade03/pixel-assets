#!/bin/bash
# 도구가 처음부터 끝까지 도는지 본다: 게임 등록 → 자와 문서 → 재기 → 맵에 세우기. 그림은 그 자리에서 만들어 쓴다.
# bash tests/smoke.sh [파이썬]      끝에 찍힌 폴더의 그림을 눈으로도 본다
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd); K="$R/plugins/pixel-assets/skills/concept-to-pixel/scripts"; P="${1:-python3} -B"; W=$(mktemp -d); cd "$W"
$P - <<'Q'
from PIL import Image, ImageDraw
i = Image.new('RGB', (320, 180), '#2a2f45'); d = ImageDraw.Draw(i); d.rectangle((0, 130, 320, 180), fill='#4a4458'); d.rectangle((200, 100, 320, 180), fill='#16324a'); i.save('screen.png')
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
$P "$K/stage.py" art 인물=인물/a/out/pic.png 소품=소품/a/out/pic.png --set >> log.txt
for f in 인물/show/나란히.png 소품/show/나란히.png 소품/show/놓은_가.png show/한벌.png; do [ -s "art/$f" ] || { echo "없음: $f"; exit 1; }; done
if command -v claude > /dev/null; then claude plugin validate "$R" > validate.txt 2>&1 || { cat validate.txt; exit 1; }; fi
echo "통과. 그림: $W/art"
