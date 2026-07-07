"""옵시디언 볼트 연동 — 에이전트의 장기 기억.

OBSIDIAN_VAULT_PATH 환경변수로 지정한 볼트의 '삼신 비서' 폴더에
마크다운 노트를 쓰고, 볼트 전체에서 검색한다.
"""
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

KST = ZoneInfo("Asia/Seoul")
NOTES_SUBDIR = "삼신 비서"


def _vault() -> Path | None:
    p = os.getenv("OBSIDIAN_VAULT_PATH", "").strip()
    if not p:
        return None
    path = Path(p).expanduser()
    return path if path.is_dir() else None


def save_note(title: str, content: str) -> str:
    vault = _vault()
    if vault is None:
        return "옵시디언 볼트가 설정되지 않았습니다. .env의 OBSIDIAN_VAULT_PATH를 확인하세요."
    notes_dir = vault / NOTES_SUBDIR
    notes_dir.mkdir(parents=True, exist_ok=True)
    safe_title = "".join(c for c in title if c not in '\\/:*?"<>|').strip() or "무제"
    now = datetime.now(KST)
    file = notes_dir / f"{safe_title}.md"
    stamp = now.strftime("%Y-%m-%d %H:%M")
    if file.exists():
        with file.open("a", encoding="utf-8") as f:
            f.write(f"\n\n## {stamp}\n\n{content}\n")
        return f"기존 노트에 추가했습니다: {NOTES_SUBDIR}/{file.name}"
    file.write_text(f"# {title}\n\n생성: {stamp}\n\n{content}\n", encoding="utf-8")
    return f"노트를 저장했습니다: {NOTES_SUBDIR}/{file.name}"


def search_notes(query: str, limit: int = 5) -> str:
    vault = _vault()
    if vault is None:
        return "옵시디언 볼트가 설정되지 않았습니다. .env의 OBSIDIAN_VAULT_PATH를 확인하세요."
    query_lower = query.lower()
    hits = []
    for md in vault.rglob("*.md"):
        if ".obsidian" in md.parts or ".trash" in md.parts:
            continue
        try:
            text = md.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        name_hit = query_lower in md.stem.lower()
        idx = text.lower().find(query_lower)
        if name_hit or idx >= 0:
            snippet = ""
            if idx >= 0:
                start = max(0, idx - 80)
                snippet = text[start:idx + 120].replace("\n", " ").strip()
            rel = md.relative_to(vault)
            hits.append(f"[{rel}]\n…{snippet}…" if snippet else f"[{rel}] (제목 일치)")
            if len(hits) >= limit:
                break
    if not hits:
        return f"'{query}'와 일치하는 노트를 찾지 못했습니다."
    return "\n\n".join(hits)
