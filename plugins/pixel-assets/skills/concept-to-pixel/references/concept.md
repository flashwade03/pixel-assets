# 시안이 아직 없을 때

시안은 이미지 AI(나노바나나, 코덱스 등)가 잘한다. 사람이 뽑아 와도 되고, 부탁받으면 대신 주문해도 된다. **돈이 드는 주문은 몇 장에 얼마쯤인지 말하고 허락받은 뒤에 한다.** 주문 글에는 게임이나 사람의 이름을 넣지 않는다.

## 주문 글

지금까지 잘 나온 주문은 영어로 썼다. `[ ]`를 게임 카드와 이번 부탁에서 채운다.

```
Create exactly ONE square image: a [boss / small enemy / character] design for a [느낌] game, seen [시점: from slightly above in a three-quarter view / straight from the side], clearly FACING [보는 쪽: RIGHT], whole body visible from head to feet. [몸 비율: adult proportions with a small head / three heads tall, big hands]

Style: clean flat cel-shaded 2D game art, large simple solid volumes, NO outline, every material in at most 3 flat tones, light from [빛: the upper left], [그늘의 색: cool violet] shadows, bold readable silhouette, no gradients, no texture noise, no text, no letters.

Who: [누구인가. 시대, 몸에 지닌 것, 색 두세 가지와 강한 색 하나]

THIS DESIGN: [윤곽을 글로. 넓은가 높은가, 무게가 어디에 있는가, 무엇이 위에 솟는가, 팔은 어디에 있는가]

DETAIL PLAN: only [강한 부위] are detailed; one single second accent; everything else is large EMPTY quiet planes. No [쓰지 않는 것], no ornaments everywhere.

One single figure centred, about 80 percent of the canvas height, nothing cut off. Background: solid flat pure magenta #FF00FF everywhere, no ground, no shadow, no glow on the background.
```

- **도트로 그려 달라고 하지 않는다.** 이미지 AI가 흉내 낸 도트는 칸이 고르지 않다. 화풍도 여기서 맞추지 않는다. 화풍은 도트로 그릴 때 카드에서 온다. 시안은 덩어리와 색이 읽히면 된다.
- **몸 비율은 여기서 맞춘다.** 게임이 세 등신이면 시안도 세 등신으로 주문한다. 도트로 옮길 때 비율을 바꾸면 잴 수가 없다.
- **윤곽이 서로 아주 다른 네 장을 뽑는다.** `THIS DESIGN`만 바꾸고 나머지는 똑같이 둔다. 윤곽을 글로 정해 주지 않으면 네 장이 비슷해진다.
- **강약을 글로 적는다.** 적지 않으면 온몸에 무늬를 넣는다.
- 바탕은 몸에 없는 진한 단색으로. 그래야 `prep.py`가 깨끗이 걷는다.
- 한 곳만 모자라면 다시 뽑지 말고 그 그림을 주며 그곳만 고쳐 달라고 한다.

## 소품은 넷을 한 장에

넷을 한 장에 뽑으면 한 장 값에 네 개를 얻고, 빛과 시점이 서로 맞는다. 떼어 낼 때는 `prep.py new … --box`를 쓴다(`props.md`).

```
Create one square image with FOUR separate props for a [느낌] game, in a 2 by 2 grid. Each nearly fills its own quarter, nothing crosses into another quarter, all four bases at the same height within their quarters. Seen [내려다보는 게임: from above at about 45 degrees, so the TOP FACES of roofs, lids and bases are clearly visible / 옆에서 보는 게임: straight from the side at eye level], light from [the upper left].

Top left: [물건. 재료, 낡은 정도, 이것이 없으면 다른 물건이 되는 것]. Top right: […]. Bottom left: […]. Bottom right: […].

Style: [위 주문 글의 Style 문단 그대로]

On each object only [손이 갈 자리] is detailed; everything else is large quiet planes. Background: solid flat pure magenta #FF00FF everywhere. Do NOT draw any ground, floor tiles, base line or shadow under the objects. No text, no letters.
```

이 배치로 두 장을 뽑아 여덟 개를 얻은 적이 있다. 그때 "땅에 서 있다"고 적었더니 석탑과 정자 밑에 돌바닥 띠가 딸려 나왔고, 거의 정면에서 본 그림이라 내려다보는 게임에 세우니 스티커처럼 납작했다. 그래서 시점과 바닥 문장을 고쳐 적었다. 고친 글로는 아직 뽑아 보지 않았으니 첫 장을 보고 더 고친다.

## 배경은 재료가 고르게 보이게

장면을 통째로 주문하면 원근과 빛이 섞여, 바닥으로 옮길 자리가 손바닥만큼만 남는다. 배경만 따로 주문한다.

```
Create exactly ONE image: a flat MATERIAL STUDY of [무엇: the worn stone paving of an old courtyard] for a [느낌] game. The same surface fills the whole image edge to edge. Seen [바닥: from directly above / 벽: straight on], NO perspective, every [slab] at the same scale. [사람과 견준 크기: each slab is about as long as an adult is tall], [놓임새: large and small slabs mixed, joints not aligned].

Light: even and overcast. No cast shadows, no spotlight, no wet glare, no vignette.

Style: [위 주문 글의 Style 문단에서 light from 부분을 뺀 것]. Mostly quiet; only a few cracks and patches of [moss].

No objects, no characters, no border, no emblem, no text, no letters.
```

먼 풍경은 `flat MATERIAL STUDY` 대신 `a wide side view of [산줄기], in [three] clearly separated layers from far to near, the farthest almost the colour of the sky`로 시작하고, 앞에 선 물건과 사람을 넣지 말라고 적는다. 이 두 글로는 아직 뽑아 보지 않았으니 첫 장을 보고 고친다.

## 도구

```
node <스킬>/scripts/nano.mjs 3 <나갈 이름> <주문 글.txt> [--ref 그림] --ar 1:1 --size 1K
```

구글의 나노바나나를 부른다. 열쇠는 환경 변수 `GEMINI_API_KEY`에서 읽고, 없으면 환경이 대신 붙여 준다고 보고 그냥 보낸다. 열쇠를 채팅이나 파일에 적게 하지 않는다. `3`이 싸고(2026년 12월에 한 장 0.03달러쯤), `pro`가 네 배쯤 비싸다. 값은 바뀌니 큰 주문 전에 확인한다.

뽑은 뒤에는 넷을 한 장에 모아 보여 주고 고르게 한다. 고른 한 장이 시안이다.
