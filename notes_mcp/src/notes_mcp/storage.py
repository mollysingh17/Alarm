import sys
import threading
from pathlib import Path

DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data")
NOTES = DATA / "notes.md"
ROUTINES = DATA / "routines.md"
LOCK = threading.Lock()


def load(path: Path = NOTES) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def save(lines: list[str], path: Path = NOTES) -> None:
    DATA.mkdir(exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    tmp.replace(path)


def numbered(lines: list[str]) -> str:
    return "\n".join(f"{i}: {line}" for i, line in enumerate(lines, 1))
