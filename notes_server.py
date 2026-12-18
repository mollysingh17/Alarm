import threading
from pathlib import Path
from mcp.server import MCPServer
import sys
import re
from datetime import date, datetime

DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)
NOTES = DATA / "notes.md"
ROUTINES = DATA / "routines.md"
LOCK = threading.Lock()
server = MCPServer("notes")


def load(path: Path = NOTES) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def save(lines: list[str], path: Path = NOTES) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    tmp.replace(path)


def numbered(lines: list[str]) -> str:
    return "\n".join(f"{i}: {line}" for i, line in enumerate(lines, 1))


@server.tool()
def read_notes() -> str:
    """Return the user's notes file, with line numbers."""
    with LOCK:
        return numbered(load())


@server.tool()
def add_item(text: str) -> str:
    """Add a new item to the end of the notes."""
    with LOCK:
        lines = load()
        lines.append(f"- {text.removeprefix('- ')}")
        save(lines)
    return f"Added: {lines[-1]}"

@server.tool()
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


@server.tool()
def delete_item(line_number: int) -> str:
    """Delete the item on this line number completely."""
    with LOCK:
        lines = load()
        if not 1 <= line_number <= len(lines):
            return f"No line {line_number}. The notes have {len(lines)} lines."
        removed = lines.pop(line_number - 1)
        save(lines)
    return f"Deleted: {removed}"


@server.tool()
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

@server.tool()
def read_routines() -> str:
    """Return the user's repeating routines (kept separate from the notes), with line numbers."""
    with LOCK:
        lines = load(ROUTINES)
    return numbered(lines) if lines else "No routines yet."


@server.tool()
def add_routine(text: str, days: str) -> str:
    """Save a NEW repeating habit, only when the user describes one. days is like "daily", "mon/wed/fri" or "every other day from Dec 16"."""
    with LOCK:
        lines = load(ROUTINES)
        lines.append(f"- {text} ({days})")
        save(lines, ROUTINES)
    return f"Routine saved: {text} ({days})"


@server.tool()
def remove_routine(line_number: int) -> str:
    """Forget the routine on this line number."""
    with LOCK:
        lines = load(ROUTINES)
        if not 1 <= line_number <= len(lines):
            return f"No routine {line_number}."
        removed = lines.pop(line_number - 1)
        save(lines, ROUTINES)
    return f"Routine removed: {removed}"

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


@server.tool()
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

if __name__ == "__main__":
    server.run()