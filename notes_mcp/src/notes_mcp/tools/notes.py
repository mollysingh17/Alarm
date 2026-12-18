import re
from datetime import date, datetime

from ..storage import LOCK, load, numbered, save


def read_notes() -> str:
    """Return the user's notes file, with line numbers."""
    with LOCK:
        return numbered(load())


def add_item(text: str) -> str:
    """Add a new item to the end of the notes."""
    with LOCK:
        lines = load()
        lines.append(f"- {text.removeprefix('- ')}")
        save(lines)
    return f"Added: {lines[-1]}"


def cross_off(line_number: int) -> str:
    """Cross off (strike through) the item on this line number."""
    with LOCK:
        lines = load()
        if not 1 <= line_number <= len(lines):
            return f"No line {line_number}. The notes have {len(lines)} lines."
        line = lines[line_number - 1]
        if line.startswith("- ~~"):
            return f"Already crossed off: {line}"
        lines[line_number - 1] = f"- ~~{line.removeprefix('- ')}~~"
        save(lines)
    return f"Crossed off: {line}"


def delete_item(line_number: int) -> str:
    """Delete the item on this line number completely."""
    with LOCK:
        lines = load()
        if not 1 <= line_number <= len(lines):
            return f"No line {line_number}. The notes have {len(lines)} lines."
        removed = lines.pop(line_number - 1)
        save(lines)
    return f"Deleted: {removed}"


def edit_item(line_number: int, new_text: str) -> str:
    """Replace the text of the item on this line number."""
    with LOCK:
        lines = load()
        if not 1 <= line_number <= len(lines):
            return f"No line {line_number}. The notes have {len(lines)} lines."
        old = lines[line_number - 1]
        lines[line_number - 1] = f"- {new_text.removeprefix('- ')}"
        save(lines)
    return f"Changed: {old} -> {lines[line_number - 1]}"


def item_date(line: str, today: date) -> date | None:
    m = re.search(r"\(([A-Z][a-z]{2} \d{1,2})( \d{4})?\)", line)
    if not m:
        return None
    year = int(m.group(2)) if m.group(2) else today.year
    d = datetime.strptime(f"{m.group(1)} {year}", "%b %d %Y").date()
    if not m.group(2):
        if (d - today).days > 180:
            d = d.replace(year=year - 1)
        elif (d - today).days < -180:
            d = d.replace(year=year + 1)
    return d


def clear_expired(today: str) -> str:
    """Delete every item dated before today (today is YYYY-MM-DD)."""
    day = date.fromisoformat(today)
    with LOCK:
        keep, gone = [], []
        for line in load():
            d = item_date(line, day)
            (gone if d and d < day else keep).append(line)
        save(keep)
    return "Removed:\n" + "\n".join(gone) if gone else "Nothing expired."