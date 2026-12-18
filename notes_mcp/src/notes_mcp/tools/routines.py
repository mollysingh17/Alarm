from ..storage import LOCK, ROUTINES, load, numbered, save


def read_routines() -> str:
    """Return the user's repeating routines (kept separate from the notes), with line numbers."""
    with LOCK:
        lines = load(ROUTINES)
    return numbered(lines) if lines else "No routines yet."


def add_routine(text: str, days: str) -> str:
    """Save a NEW repeating habit, only when the user describes one. days is like "daily", "mon/wed/fri" or "every other day from Dec 16"."""
    with LOCK:
        lines = load(ROUTINES)
        lines.append(f"- {text} ({days})")
        save(lines, ROUTINES)
    return f"Routine saved: {text} ({days})"


def remove_routine(line_number: int) -> str:
    """Forget the routine on this line number."""
    with LOCK:
        lines = load(ROUTINES)
        if not 1 <= line_number <= len(lines):
            return f"No routine {line_number}."
        removed = lines.pop(line_number - 1)
        save(lines, ROUTINES)
    return f"Routine removed: {removed}"