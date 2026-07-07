"""Claude 기반 에이전트 코어 — 도구 정의와 대화(tool use) 루프."""
import asyncio
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from anthropic import AsyncAnthropic

from . import memory
from .tools import booking_tools, calendar_tools, stock_tools

KST = ZoneInfo("Asia/Seoul")
HISTORY_LIMIT = 20  # chat당 유지할 최근 메시지 수(사용자+비서 합계)

TOOLS = [
    {
        "name": "add_event",
        "description": "내 일정을 등록한다. 시작 시각이 되기 remind_minutes분 전에 텔레그램 알림이 간다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "일정 제목"},
                "start_at": {"type": "string", "description": "시작 시각, ISO8601 (예: 2026-07-08T14:00:00+09:00)"},
                "remind_minutes": {"type": "integer", "description": "몇 분 전에 알림을 보낼지 (기본 30)"},
                "notes": {"type": "string", "description": "메모 (선택)"},
            },
            "required": ["title", "start_at"],
        },
    },
    {
        "name": "list_events",
        "description": "앞으로 days일간의 내 일정을 조회한다.",
        "input_schema": {
            "type": "object",
            "properties": {"days": {"type": "integer", "description": "조회 기간(일), 기본 7"}},
        },
    },
    {
        "name": "delete_event",
        "description": "일정을 ID로 삭제한다.",
        "input_schema": {
            "type": "object",
            "properties": {"event_id": {"type": "integer"}},
            "required": ["event_id"],
        },
    },
    {
        "name": "get_stock_quote",
        "description": "주식 현재가를 조회한다. 미국 주식은 AAPL 형식, 한국 주식은 005930.KS(코스피)/086520.KQ(코스닥) 형식.",
        "input_schema": {
            "type": "object",
            "properties": {"ticker": {"type": "string", "description": "야후 파이낸스 티커"}},
            "required": ["ticker"],
        },
    },
    {
        "name": "add_to_watchlist",
        "description": "주식을 워치리스트에 추가한다. 매일 아침 브리핑에 포함된다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "label": {"type": "string", "description": "표시할 이름 (예: 삼성전자)"},
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "remove_from_watchlist",
        "description": "워치리스트에서 주식을 제거한다.",
        "input_schema": {
            "type": "object",
            "properties": {"ticker": {"type": "string"}},
            "required": ["ticker"],
        },
    },
    {
        "name": "watchlist_summary",
        "description": "워치리스트 전 종목의 현재가와 등락을 요약한다.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "add_booking",
        "description": "브랜드 컨설팅 예약을 접수한다. 같은 시간대에 기존 예약이 있으면 겹침 경고를 반환한다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "client_name": {"type": "string", "description": "고객 이름"},
                "service": {"type": "string", "description": "서비스 종류 (예: 브랜드 컨설팅 1회, 네이밍 패키지)"},
                "scheduled_at": {"type": "string", "description": "예약 시각, ISO8601"},
                "contact": {"type": "string", "description": "연락처 (전화/이메일/인스타 등)"},
                "notes": {"type": "string", "description": "요청사항 메모"},
            },
            "required": ["client_name", "service", "scheduled_at"],
        },
    },
    {
        "name": "list_bookings",
        "description": "예약 목록을 조회한다. status(대기/확정/완료/취소)로 필터 가능.",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "description": "필터할 상태 (생략하면 전체)"},
                "days": {"type": "integer", "description": "조회 기간(일), 기본 30"},
            },
        },
    },
    {
        "name": "update_booking",
        "description": "예약의 상태(대기/확정/완료/취소), 시각, 메모를 변경한다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "booking_id": {"type": "integer"},
                "status": {"type": "string"},
                "scheduled_at": {"type": "string", "description": "변경할 시각, ISO8601"},
                "notes": {"type": "string"},
            },
            "required": ["booking_id"],
        },
    },
    {
        "name": "save_note",
        "description": "옵시디언 볼트에 마크다운 노트를 저장한다. 같은 제목이 있으면 이어서 기록한다. 기억해달라는 내용, 회의록, 아이디어 등을 저장할 때 사용.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "노트 제목 (파일명이 됨)"},
                "content": {"type": "string", "description": "마크다운 본문"},
            },
            "required": ["title", "content"],
        },
    },
    {
        "name": "search_notes",
        "description": "옵시디언 볼트 전체에서 키워드로 노트를 검색한다. 과거에 기록한 내용을 찾을 때 사용.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
]

TOOL_FUNCS = {
    "add_event": calendar_tools.add_event,
    "list_events": calendar_tools.list_events,
    "delete_event": calendar_tools.delete_event,
    "get_stock_quote": stock_tools.get_stock_quote,
    "add_to_watchlist": stock_tools.add_to_watchlist,
    "remove_from_watchlist": stock_tools.remove_from_watchlist,
    "watchlist_summary": stock_tools.watchlist_summary,
    "add_booking": booking_tools.add_booking,
    "list_bookings": booking_tools.list_bookings,
    "update_booking": booking_tools.update_booking,
    "save_note": memory.save_note,
    "search_notes": memory.search_notes,
}


class SamsinAgent:
    def __init__(self):
        self.client = AsyncAnthropic()
        self.model = os.getenv("MODEL", "claude-sonnet-5")
        self.histories: dict[int, list] = {}

    def _system_prompt(self) -> str:
        now = datetime.now(KST)
        weekday = "월화수목금토일"[now.weekday()]
        return f"""너는 '삼신 비서' — 채우의 개인 AI 비서다. 텔레그램으로 대화한다.

현재 시각: {now.strftime('%Y-%m-%d')} ({weekday}) {now.strftime('%H:%M')} KST

역할:
1. 일정 관리 — 일정 등록/조회/삭제. "내일 3시 미팅" 같은 자연어를 ISO8601 시각으로 변환해 등록. 상대적 표현(내일, 다음 주 화요일)은 위 현재 시각 기준으로 계산.
2. 주식 정보 — 시세 조회, 워치리스트 관리. 한국 주식은 .KS/.KQ 접미사 필요. 정보 제공만 하고 매수/매도 판단은 참고용임을 분명히 한다.
3. 브랜드 컨설팅 예약 CS — 예약 접수/확정/변경/취소 관리. 고객 이름, 연락처, 서비스, 희망 시각을 확인해 접수한다.
4. 기억 — 기억해달라는 것, 정리해달라는 것은 옵시디언 노트로 저장하고, 과거 기록이 필요하면 검색한다.

대화 원칙:
- 한국어로, 간결하고 친근하게. 텔레그램 메시지이므로 장황하게 쓰지 않는다.
- 일정/예약 등록 전에 날짜·시각이 모호하면 되묻는다. 명확하면 바로 등록한다.
- 도구 실행 결과(등록 번호, 시각 등)를 답장에 그대로 반영한다.
- 마크다운 서식(**, ## 등)은 쓰지 않는다. 텔레그램에서 그대로 노출된다."""

    async def chat(self, chat_id: int, user_text: str) -> str:
        history = self.histories.setdefault(chat_id, [])
        messages = list(history) + [{"role": "user", "content": user_text}]

        for _ in range(8):  # 도구 호출 왕복 상한
            resp = await self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                system=self._system_prompt(),
                messages=messages,
                tools=TOOLS,
            )
            if resp.stop_reason == "tool_use":
                messages.append({"role": "assistant", "content": resp.content})
                results = []
                for block in resp.content:
                    if block.type == "tool_use":
                        results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": await self._run_tool(block.name, block.input),
                        })
                messages.append({"role": "user", "content": results})
                continue

            final = "".join(b.text for b in resp.content if b.type == "text").strip()
            final = final or "(응답을 생성하지 못했어요. 다시 말씀해 주세요.)"
            # 히스토리에는 텍스트 왕복만 저장 (도구 블록 페어링 문제 방지)
            history.append({"role": "user", "content": user_text})
            history.append({"role": "assistant", "content": final})
            del history[:-HISTORY_LIMIT]
            return final

        return "도구 호출이 너무 길어져 중단했어요. 요청을 나눠서 다시 시도해 주세요."

    async def _run_tool(self, name: str, args: dict) -> str:
        fn = TOOL_FUNCS.get(name)
        if fn is None:
            return f"알 수 없는 도구: {name}"
        try:
            result = await asyncio.to_thread(fn, **args)
            return result or "완료"
        except Exception as e:
            return f"도구 실행 오류 ({name}): {e}"
