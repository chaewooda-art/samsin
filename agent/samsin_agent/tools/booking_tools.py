"""브랜드 컨설팅 예약 CS 도구 — 예약 접수/조회/상태 변경."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ..db import get_conn

KST = ZoneInfo("Asia/Seoul")
STATUSES = ("대기", "확정", "완료", "취소")


def _parse(dt_str: str) -> datetime:
    dt = datetime.fromisoformat(dt_str)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=KST)
    return dt


def _fmt(dt: datetime) -> str:
    weekday = "월화수목금토일"[dt.weekday()]
    return dt.strftime(f"%m/%d({weekday}) %H:%M")


def add_booking(client_name: str, service: str, scheduled_at: str,
                contact: str = "", notes: str = "") -> str:
    dt = _parse(scheduled_at)
    with get_conn() as conn:
        # 같은 시간대(±1시간) 기존 예약과 겹치는지 확인
        rows = conn.execute(
            "SELECT * FROM bookings WHERE status IN ('대기','확정')").fetchall()
        for r in rows:
            if abs((_parse(r["scheduled_at"]) - dt).total_seconds()) < 3600:
                return (f"주의: {_fmt(_parse(r['scheduled_at']))}에 기존 예약 "
                        f"(#{r['id']} {r['client_name']}, {r['status']})과 겹칩니다. "
                        f"그래도 진행하려면 다른 시간을 잡거나 기존 예약을 조정하세요.")
        cur = conn.execute(
            "INSERT INTO bookings (client_name, contact, service, scheduled_at, notes) "
            "VALUES (?, ?, ?, ?, ?)",
            (client_name, contact, service, dt.isoformat(), notes),
        )
    return (f"예약 접수 완료 (#{cur.lastrowid}) — {client_name}님 / {service} / "
            f"{_fmt(dt)} / 상태: 대기")


def list_bookings(status: str = "", days: int = 30) -> str:
    now = datetime.now(KST)
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM bookings ORDER BY scheduled_at").fetchall()
    lines = []
    for r in rows:
        dt = _parse(r["scheduled_at"])
        if status and r["status"] != status:
            continue
        if not (now - timedelta(days=1) <= dt <= now + timedelta(days=days)):
            continue
        contact = f" / {r['contact']}" if r["contact"] else ""
        note = f" — {r['notes']}" if r["notes"] else ""
        lines.append(f"#{r['id']} [{r['status']}] {_fmt(dt)} {r['client_name']} / {r['service']}{contact}{note}")
    if not lines:
        cond = f"'{status}' 상태의 " if status else ""
        return f"앞으로 {days}일간 {cond}예약이 없습니다."
    return "\n".join(lines)


def update_booking(booking_id: int, status: str = "", scheduled_at: str = "",
                   notes: str = "") -> str:
    if status and status not in STATUSES:
        return f"상태는 {'/'.join(STATUSES)} 중 하나여야 합니다."
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
        if not row:
            return f"예약 #{booking_id}를 찾지 못했습니다."
        new_status = status or row["status"]
        new_at = _parse(scheduled_at).isoformat() if scheduled_at else row["scheduled_at"]
        new_notes = notes if notes else row["notes"]
        conn.execute(
            "UPDATE bookings SET status = ?, scheduled_at = ?, notes = ? WHERE id = ?",
            (new_status, new_at, new_notes, booking_id),
        )
    return (f"예약 #{booking_id} 수정 완료 — {row['client_name']}님 / "
            f"{_fmt(_parse(new_at))} / 상태: {new_status}")
