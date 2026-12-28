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

## 도구

```
node <스킬>/scripts/nano.mjs 3 <나갈 이름> <주문 글.txt> [--ref 그림] --ar 1:1 --size 1K
```

구글의 나노바나나를 부른다. 열쇠는 환경 변수 `GEMINI_API_KEY`에서 읽고, 없으면 환경이 대신 붙여 준다고 보고 그냥 보낸다. 열쇠를 채팅이나 파일에 적게 하지 않는다. `3`이 싸고(2026년 12월에 한 장 0.03달러쯤), `pro`가 네 배쯤 비싸다. 값은 바뀌니 큰 주문 전에 확인한다.

뽑은 뒤에는 넷을 한 장에 모아 보여 주고 고르게 한다. 고른 한 장이 시안이다.
