"""주식 정보 도구 — yfinance 기반 시세 조회와 워치리스트.

티커 표기: 미국 주식은 AAPL, TSLA 그대로. 한국 주식은 KRX 코드 뒤에
.KS(코스피) / .KQ(코스닥)를 붙임. 예: 삼성전자 005930.KS, 에코프로 086520.KQ
"""
import yfinance as yf

from ..db import get_conn


def _quote_line(ticker: str, label: str = "") -> str:
    t = yf.Ticker(ticker)
    fi = t.fast_info
    price = fi.last_price
    prev = fi.previous_close
    currency = fi.currency or ""
    name = label or ticker
    if price is None or prev in (None, 0):
        return f"{name}: 시세를 가져오지 못했습니다."
    chg = price - prev
    pct = chg / prev * 100
    return f"{name} ({ticker}): {price:,.2f} {currency}  {chg:+,.2f} ({pct:+.2f}%)"


def get_stock_quote(ticker: str) -> str:
    try:
        return _quote_line(ticker)
    except Exception as e:
        return f"{ticker} 시세 조회 실패: {e}"


def add_to_watchlist(ticker: str, label: str = "") -> str:
    # 등록 전에 유효한 티커인지 한 번 조회해 확인
    check = get_stock_quote(ticker)
    if "실패" in check or "가져오지 못했" in check:
        return f"워치리스트에 추가하지 않았습니다. {check}"
    with get_conn() as conn:
        conn.execute("INSERT OR REPLACE INTO watchlist (ticker, label) VALUES (?, ?)", (ticker, label))
    return f"워치리스트 추가: {label or ticker} ({ticker})\n{check}"


def remove_from_watchlist(ticker: str) -> str:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker,))
    return f"워치리스트에서 제거: {ticker}" if cur.rowcount else f"워치리스트에 {ticker}가 없습니다."


def watchlist_summary() -> str:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM watchlist ORDER BY ticker").fetchall()
    if not rows:
        return "워치리스트가 비어 있습니다. 예: \"삼성전자(005930.KS) 워치리스트에 넣어줘\""
    lines = []
    for r in rows:
        try:
            lines.append(_quote_line(r["ticker"], r["label"]))
        except Exception as e:
            lines.append(f"{r['ticker']}: 조회 실패 ({e})")
    return "\n".join(lines)
