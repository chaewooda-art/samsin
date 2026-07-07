"""삼신 비서 — 텔레그램 개인 AI 에이전트 진입점.

실행: python main.py  (.env 설정 필요, README.md 참고)
"""
import asyncio
import datetime as dt
import logging
import os
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (Application, CommandHandler, ContextTypes,
                          MessageHandler, filters)

load_dotenv()

from samsin_agent.agent import SamsinAgent  # noqa: E402  (.env 로드 후 임포트)
from samsin_agent.tools import calendar_tools, stock_tools  # noqa: E402

KST = ZoneInfo("Asia/Seoul")
TG_MAX = 4096

logging.basicConfig(format="%(asctime)s %(name)s %(levelname)s %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("samsin")

agent = SamsinAgent()


def owner_chat_id() -> int | None:
    raw = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    return int(raw) if raw else None


def is_allowed(chat_id: int) -> bool:
    owner = owner_chat_id()
    return owner is None or chat_id == owner


async def send_chunked(bot, chat_id: int, text: str):
    for i in range(0, len(text), TG_MAX):
        await bot.send_message(chat_id=chat_id, text=text[i:i + TG_MAX])


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if not is_allowed(chat_id):
        return
    owner = owner_chat_id()
    hint = "" if owner else (
        f"\n\n먼저 .env에 TELEGRAM_CHAT_ID={chat_id} 를 추가하고 재시작하세요."
        "\n(설정해야 리마인드/브리핑을 받을 수 있고, 다른 사람의 접근이 차단됩니다.)"
    )
    await update.message.reply_text(
        f"안녕하세요, 삼신 비서입니다. (chat_id: {chat_id}){hint}\n\n"
        "이렇게 말을 걸어보세요:\n"
        "· 내일 오후 3시에 미팅 잡아줘, 1시간 전에 알려줘\n"
        "· 이번 주 일정 보여줘\n"
        "· 삼성전자랑 테슬라 주가 알려줘 / 워치리스트에 넣어줘\n"
        "· 김OO님 다음 주 화요일 2시 브랜드 컨설팅 예약 접수해줘\n"
        "· 이 아이디어 옵시디언에 기록해줘: …"
    )


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if not is_allowed(chat_id) or not update.message or not update.message.text:
        return
    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    try:
        reply = await agent.chat(chat_id, update.message.text)
    except Exception:
        log.exception("agent error")
        reply = "처리 중 오류가 났어요. 잠시 후 다시 시도해 주세요."
    await send_chunked(context.bot, chat_id, reply)


async def check_reminders(context: ContextTypes.DEFAULT_TYPE):
    owner = owner_chat_id()
    if owner is None:
        return
    for ev in await asyncio.to_thread(calendar_tools.due_reminders):
        note = f"\n메모: {ev['notes']}" if ev["notes"] else ""
        await context.bot.send_message(
            chat_id=owner,
            text=f"⏰ 리마인드 — {ev['start']} {ev['title']}{note}",
        )


async def daily_briefing(context: ContextTypes.DEFAULT_TYPE):
    owner = owner_chat_id()
    if owner is None:
        return
    events = await asyncio.to_thread(calendar_tools.list_events, 1)
    stocks = await asyncio.to_thread(stock_tools.watchlist_summary)
    today = dt.datetime.now(KST).strftime("%m/%d")
    text = f"🌅 {today} 아침 브리핑\n\n[오늘 일정]\n{events}\n\n[워치리스트]\n{stocks}"
    await send_chunked(context.bot, owner, text)


def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit(".env에 TELEGRAM_BOT_TOKEN을 설정하세요. (README.md 참고)")
    if not os.getenv("ANTHROPIC_API_KEY", "").strip():
        raise SystemExit(".env에 ANTHROPIC_API_KEY를 설정하세요. (README.md 참고)")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))

    briefing_hour = int(os.getenv("BRIEFING_HOUR", "8"))
    app.job_queue.run_repeating(check_reminders, interval=60, first=10)
    app.job_queue.run_daily(daily_briefing, time=dt.time(briefing_hour, 0, tzinfo=KST))

    log.info("삼신 비서 시작 (model=%s, briefing=%02d:00 KST)", agent.model, briefing_hour)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
