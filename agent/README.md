# 삼신 비서 — 맥미니에서 돌리는 나만의 개인 AI 에이전트

텔레그램으로 대화하는 개인 비서입니다. Claude API를 두뇌로 쓰고, 맥미니에서 24시간 돌아갑니다.

**할 수 있는 것**

| 기능 | 예시 |
|---|---|
| 일정 관리 + 리마인드 | "내일 오후 3시 미팅 잡아줘, 1시간 전에 알려줘" → 시간 되면 텔레그램 알림 |
| 주식 정보 | "삼성전자 주가 알려줘", "테슬라 워치리스트에 넣어줘" → 매일 아침 브리핑 포함 |
| 브랜드 컨설팅 예약 CS | "김OO님 화요일 2시 컨설팅 예약 접수해줘" → 접수/확정/변경/취소, 시간 겹침 감지 |
| 옵시디언 기억 | "이 아이디어 기록해줘", "지난번 OO 관련 메모 찾아줘" → 볼트에 노트 저장/검색 |
| 아침 브리핑 | 매일 아침 8시(변경 가능)에 오늘 일정 + 워치리스트 시세 자동 발송 |

## 구조

```
텔레그램 앱 (휴대폰)
      │
      ▼
main.py ── 텔레그램 봇 (python-telegram-bot)
      │      ├─ 1분마다: 리마인드 체크 → 알림 발송
      │      └─ 매일 아침: 브리핑 발송
      ▼
samsin_agent/agent.py ── Claude 에이전트 (tool use 루프)
      │
      ├─ tools/calendar_tools.py   일정 (SQLite)
      ├─ tools/stock_tools.py      주식 (yfinance)
      ├─ tools/booking_tools.py    예약 CS (SQLite)
      └─ memory.py                 옵시디언 볼트 노트 저장/검색
```

데이터는 전부 로컬(`agent/data/samsin.db` + 옵시디언 볼트)에 남습니다. 외부로 나가는 건 Claude API 호출과 야후 파이낸스 시세 조회뿐입니다.

## 설치 (맥미니)

### 1. 준비물

- Python 3.11 이상: `brew install python@3.12` (Homebrew가 없다면 [brew.sh](https://brew.sh) 참고)
- Anthropic API 키: [console.anthropic.com](https://console.anthropic.com) → API Keys
- 텔레그램 봇 토큰: 텔레그램에서 **@BotFather** 검색 → `/newbot` → 이름 입력 → 토큰 복사

### 2. 설치

```bash
git clone https://github.com/chaewooda-art/samsin.git
cd samsin/agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

`.env` 파일을 열어 `ANTHROPIC_API_KEY`, `TELEGRAM_BOT_TOKEN`을 채웁니다.

### 3. 첫 실행

```bash
python main.py
```

휴대폰 텔레그램에서 내 봇을 찾아 `/start`를 보내면 **chat_id**를 알려줍니다.
그 값을 `.env`의 `TELEGRAM_CHAT_ID`에 넣고 재시작하세요.

> chat_id를 설정해야 (1) 리마인드·아침 브리핑을 받을 수 있고, (2) 다른 사람이 봇에 말을 걸어도 무시됩니다. 꼭 설정하세요.

옵시디언 연동은 `.env`의 `OBSIDIAN_VAULT_PATH`에 볼트 폴더 경로를 넣으면 끝입니다. 에이전트가 볼트 안 `삼신 비서/` 폴더에 노트를 쓰고, 검색은 볼트 전체를 대상으로 합니다.

### 4. 24시간 자동 실행 (launchd)

맥미니가 켜져 있는 동안 항상 돌고, 죽으면 자동 재시작되게 합니다.

`~/Library/LaunchAgents/com.samsin.agent.plist` 파일 생성 (경로 2곳은 본인 것으로 수정):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.samsin.agent</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/내계정/samsin/agent/.venv/bin/python</string>
    <string>/Users/내계정/samsin/agent/main.py</string>
  </array>
  <key>WorkingDirectory</key><string>/Users/내계정/samsin/agent</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>/tmp/samsin-agent.log</string>
  <key>StandardErrorPath</key><string>/tmp/samsin-agent.log</string>
</dict>
</plist>
```

```bash
launchctl load ~/Library/LaunchAgents/com.samsin.agent.plist   # 등록 + 시작
tail -f /tmp/samsin-agent.log                                   # 로그 확인
launchctl unload ~/Library/LaunchAgents/com.samsin.agent.plist # 중지
```

맥미니 설정에서 **자동 잠자기 방지**(시스템 설정 → 에너지 → "디스플레이가 꺼져 있을 때 자동으로 잠자기 방지")를 켜두세요.

## 사용 예시

```
나: 내일 오후 2시에 스튜디오 미팅, 30분 전에 알려줘
봇: 일정 등록 완료 (#3): 스튜디오 미팅 — 07/08(수) 14:00, 30분 전 알림

나: 삼성전자랑 엔비디아 주가
봇: 삼성전자 (005930.KS): 61,300 KRW +900 (+1.49%)
    NVDA: 172.41 USD -2.10 (-1.20%)

나: 박서연님이 다음 주 목요일 11시에 브랜드 컨설팅 받고 싶대. 연락처는 인스타 @seoyeon
봇: 예약 접수 완료 (#1) — 박서연님 / 브랜드 컨설팅 / 07/16(목) 11:00 / 상태: 대기

나: 1번 예약 확정으로 바꿔줘
봇: 예약 #1 수정 완료 — 박서연님 / 07/16(목) 11:00 / 상태: 확정
```

한국 주식 티커는 종목코드 + `.KS`(코스피) / `.KQ`(코스닥)입니다. "삼성전자"라고만 말해도 에이전트가 알아서 변환하지만, 애매한 종목은 코드를 알려주면 정확합니다.

## 비용

기본 모델은 `claude-sonnet-5`입니다. 개인 비서 용도(하루 수십 회 대화)면 월 몇 달러 수준입니다. 더 똑똑하게 쓰려면 `.env`에서 `MODEL=claude-opus-4-8`로 바꾸면 됩니다(비용 증가).

## 확장 아이디어

- **구글 캘린더 연동** — 지금은 로컬 SQLite 일정. Google Calendar API를 붙이면 기존 캘린더와 동기화 가능.
- **한국 주식 고도화** — yfinance는 지연 시세. 한국투자증권 KIS Developers API(무료)를 붙이면 실시간 시세·잔고 조회까지 가능.
- **예약 CS 자동화** — 지금은 내가 봇에게 지시해 접수하는 구조. 고객용 봇을 따로 만들거나, 폼(Tally 등) 제출 → 웹훅으로 자동 접수하는 구조로 확장 가능.
- **음성 메시지** — 텔레그램 음성 메시지를 Whisper로 받아쓰기해 처리.
- **오픈소스 대안** — 직접 만들지 않고 쓰는 쪽이라면 OpenClaw(구 Clawdbot) 같은 오픈소스 개인 에이전트도 맥미니 + 텔레그램 조합으로 인기가 많습니다. 이 프로젝트는 그보다 단순하지만 코드 전체가 내 손에 있어 원하는 대로 뜯어고치기 좋습니다.

## 문제 해결

- **봇이 응답 없음** — `tail -f /tmp/samsin-agent.log`에서 오류 확인. 대부분 API 키 문제.
- **리마인드가 안 옴** — `.env`에 `TELEGRAM_CHAT_ID` 설정했는지, 재시작했는지 확인.
- **한국 주식 조회 실패** — 티커에 `.KS`/`.KQ` 접미사가 붙었는지 확인.
- **옵시디언 저장 안 됨** — `OBSIDIAN_VAULT_PATH`가 실제 존재하는 폴더인지 확인.
