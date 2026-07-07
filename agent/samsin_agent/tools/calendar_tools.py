"""일정 관리 도구 — 등록/조회/삭제 + 리마인드 대상 추출."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ..db import get_conn

KST = ZoneInfo("Asia/Seoul")


def _parse(dt_str: str) -> datetime:
    dt = datetime.fromisoformat(dt_str)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=KST)
    return dt


def _fmt(dt: datetime) -> str:
    weekday = "월화수목금토일"[dt.weekday()]
    return dt.strftime(f"%m/%d({weekday}) %H:%M")


def add_event(title: str, start_at: str, remind_minutes: int = 30, notes: str = "") -> str:
    dt = _parse(start_at)
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO events (title, start_at, remind_minutes, notes) VALUES (?, ?, ?, ?)",
            (title, dt.isoformat(), remind_minutes, notes),
        )
    return f"일정 등록 완료 (#{cur.lastrowid}): {title} — {_fmt(dt)}, {remind_minutes}분 전 알림"


def list_events(days: int = 7) -> str:
    now = datetime.now(KST)
    until = now + timedelta(days=days)
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM events ORDER BY start_at").fetchall()
    lines = []
    for r in rows:
        dt = _parse(r["start_at"])
        if now - timedelta(hours=12) <= dt <= until:
            note = f" — {r['notes']}" if r["notes"] else ""
            lines.append(f"#{r['id']} {_fmt(dt)} {r['title']}{note}")
    return "\n".join(lines) if lines else f"앞으로 {days}일간 등록된 일정이 없습니다."


def delete_event(event_id: int) -> str:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
    return f"일정 #{event_id} 삭제 완료" if cur.rowcount else f"일정 #{event_id}를 찾지 못했습니다."


def due_reminders() -> list[dict]:
    """알림 시각이 된 (아직 안 보낸) 일정을 반환하고 reminded 처리."""
    now = datetime.now(KST)
    due = []
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM events WHERE reminded = 0").fetchall()
        for r in rows:
            start = _parse(r["start_at"])
            remind_at = start - timedelta(minutes=r["remind_minutes"])
            # 알림 시각이 지났고, 일정 자체가 하루 이상 지난 건 아닌 경우
            if remind_at <= now and start > now - timedelta(days=1):
                due.append({"id": r["id"], "title": r["title"], "start": _fmt(start), "notes": r["notes"]})
                conn.execute("UPDATE events SET reminded = 1 WHERE id = ?", (r["id"],))
    return due
