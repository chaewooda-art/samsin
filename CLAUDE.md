# 삼신 · 사주 풀이 — 작업 안내

삼신할머니가 사주를 봐주는 웹앱. 결과물은 **`index.html` 한 파일**(React·Recharts·CSS 모두 내장, API 키·서버 불필요)이고 GitHub Pages로 게시한다.

- 저장소: `chaewooda-art/samsin` (브랜치 `main`)
- 게시 주소: https://chaewooda-art.github.io/samsin/
- 사용자: 김채우(채우다). 한국어로, 짧고 바로 실행하는 방식을 선호한다.

## 명령

```bash
npm install                 # 처음 한 번
npm run build               # src/saju-app.jsx → index.html
npm run verify:install      # 처음 한 번 (검증용 크롬 내려받기)
npm run verify              # index.html 동작 검증 (11개 항목, 실패 시 종료코드 1)
npm run verify -- https://chaewooda-art.github.io/samsin/   # 배포 사이트 검증
```

수정 후에는 항상 `npm run build` → `npm run verify` 순서로 돌리고, 둘 다 통과한 뒤 `index.html`과 소스를 함께 커밋한다. 검증 스크린샷·PDF는 `.verify/`에 생긴다(커밋 안 함).

## 구조

| 파일 | 역할 |
|---|---|
| `src/saju-app.jsx` | 앱 전체 소스(React 컴포넌트 하나 파일). **여기만 고친다.** |
| `index.html` | 빌드 결과물. 직접 고치지 말 것 — 다음 빌드에서 덮어써진다. |
| `scripts/build.mjs` | esbuild 번들 + Tailwind 미리 컴파일 + 라이브러리 인라인 |
| `scripts/verify.mjs` | 헤드리스 크롬으로 입력→풀이→PDF 검증 |
| `tailwind.config.cjs`, `src/tailwind.css` | Tailwind 설정(소스에서 쓰는 클래스만 CSS로 뽑음) |

`src/saju-app.jsx` 안의 주요 부분(함수 이름으로 찾을 것):
- 7행 `SAMSIN_IMG` — 할머니 이미지 base64(수백 KB 한 줄). **파일을 통째로 읽지 말고** Grep이나 offset으로 필요한 부분만 읽는다.
- `LUNAR`, `lunarToSolar` — 음력 1940–2035 변환표(전수검증 완료)
- `toJD` · `solarLong` · `solarTermJD` · `dayIdx` · `yearIdx` · `monthInfo` · `hourInfo` — 절기 기반 명식 계산
- `analyze()` — 오행·십신·신강약·격국·조후·용신(억부+조후+격국 희용신)·충/합·12운성·신살·대운·세운·점수·MBTI 추정
- `buildSections()` — 23장 풀이 문장(할머니 말투)
- `Landing` · `InputScreen` — 할머니 이미지 위 손바닥에 입력 카드가 얹히는 첫 화면
- `Result` — 6막 구성 결과 화면 + PDF 저장 버튼

## 지켜야 할 것

- **명식 엔진 회귀 금지.** 기준 사주: 음력 1987-12-19 07:42 남자 → 양력 1988-02-06 → 팔자 戊辰(년) 甲寅(월) 辛卯(일) 壬辰(시), 일간 辛金, 신약, 정재격, 일지 12운성 절, 신살 천을귀인·역마·화개. `npm run verify`가 이 명식을 확인한다.
- **말투:** 풀이는 인자한 할머니 말투(~란다, ~거라, ~지, 오냐). 단점은 짧고 따끔하게 짚되 반드시 다독이며 끝낸다.
- **호칭:** 이름은 성을 빼고 받침에 따라 "채우야 / 민준아". 이름이 없으면 호칭 없이 "너".
- **Tailwind 클래스는 완성된 문자열로만** 쓴다(`"text-" + size`처럼 조립하면 빌드 CSS에 빠진다). 새 클래스를 써도 `npm run build`가 알아서 포함한다.
- 외부 API 호출·API 키를 넣지 않는다(예전 'AI 총평'은 일부러 뺐다).
- 사주는 전통 해석 체계라는 고지 문구를 유지한다.

## GitHub Pages 게시

`index.html`이 저장소 루트에 있으므로 `main` 브랜치 루트에서 바로 게시된다.

```bash
gh api repos/chaewooda-art/samsin --jq .has_pages          # false면 아직 꺼져 있음
gh api -X POST repos/chaewooda-art/samsin/pages \
  -f "source[branch]=main" -f "source[path]=/"              # 켜기 (한 번만)
gh api repos/chaewooda-art/samsin/pages --jq .status        # built 될 때까지 1~2분
npm run verify -- https://chaewooda-art.github.io/samsin/   # 라이브 검증
```

`gh`를 쓸 수 없으면: 저장소 Settings → Pages → Source "Deploy from a branch" → `main` / `(root)` → Save.
