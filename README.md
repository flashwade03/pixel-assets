# pixel-assets

시안 한 장을 게임에 바로 세울 도트 그림으로 만드는 클로드 플러그인입니다. 쓰는 법은 [플러그인 소개](plugins/pixel-assets/README.md)에 있습니다.

## 연결하기 (한 번만)

**claude.ai 계정** (웹, 앱, 클라우드 대화)

1. https://claude.ai/customize/plugins 에서 **Add → Add marketplace**를 누르고 `flashwade03/pixel-assets`를 넣습니다.
2. 목록에 나온 플러그인을 열어 **Add**를 누릅니다.
3. **Sync automatically**를 켭니다. 새 판을 바로 받고 싶으면 **Check for updates**를 누릅니다.

새로 시작하는 대화부터 쓰입니다.

**내 컴퓨터의 클로드 코드**

    claude plugin install pixel-assets --marketplace flashwade03/pixel-assets

## 고칠 때

1. `plugins/pixel-assets/`를 고칩니다.
2. `bash tests/smoke.sh`로 도구가 처음부터 끝까지 도는지 봅니다. 찍힌 그림도 한 번 열어 봅니다.
3. `plugins/pixel-assets/.claude-plugin/plugin.json`의 `version`을 올립니다. 올리지 않으면 받아 간 쪽이 옛 판을 계속 쓸 수 있습니다. 판 번호는 여기 한 곳에만 적습니다.
4. 새 가지에 커밋해서 올리고, PR을 만들어 합칩니다. 첫 줄에 판 번호와 달라진 것을 적으면 나중에 되돌릴 판을 찾기 쉽습니다.

**`main`에 바로 올리지 않습니다.** claude.ai는 합쳐진 PR만 알아채고, 바로 올린 커밋은 놓칩니다([신고된 문제](https://github.com/anthropics/claude-code/issues/93825)). 그러면 **Sync automatically**를 켜 두어도 새 판이 계정에 들어오지 않습니다.

## 라이선스

[MIT](LICENSE)입니다. 이름표 글자만 [SIL Open Font License 1.1](plugins/pixel-assets/skills/concept-to-pixel/assets/labels-LICENSE.txt)을 따릅니다.
