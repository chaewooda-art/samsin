# 삼신 · 사주 풀이

삼신할머니가 봐주는 사주 풀이 웹앱.

**바로 보기:** https://chaewooda-art.github.io/samsin/

## 기능
- 양력/음력(윤달) · 태어난 시각(모름 가능) · 성별 · 이름 · MBTI(선택) 입력
- 절기 기반 명식(사주팔자) 계산 — 음력 1940–2035 변환 내장
- 격국 · 조후 · 용신 · 충/합 · 12운성 · 신살 · 대운 · 세운 분석
- 할머니 말투로 풀어주는 23장 풀이 (사주로 본 성향유형 + MBTI 교차해석 포함)
- 풀이 전체 PDF 저장

## 구성
- `index.html` — 단일 파일 완성본(약 0.9MB). React·Recharts와 미리 컴파일한 Tailwind CSS가 모두 내장돼 있어 파일을 더블클릭해도 열림. API 키 불필요.
- `src/saju-app.jsx` — 앱 원본 소스. 수정은 여기서 하고 빌드해서 `index.html`을 만든다.
- `scripts/` — 빌드(`build.mjs`)와 동작 검증(`verify.mjs`).
- `CLAUDE.md` — Claude Code용 작업 안내(구조·규칙·게시 방법).

## 설치·실행
```bash
npm install
npm run build              # index.html 생성
npm run verify:install     # 처음 한 번
npm run verify             # 입력→풀이→PDF 자동 검증
```

> 사주는 과학적 예측이 아닌 전통 해석 체계이며, 점수·지표·성향유형은 명식 구조에서 산출한 상대값입니다.
