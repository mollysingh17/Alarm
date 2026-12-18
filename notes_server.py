from pathlib import Path
from mcp.server import MCPServer

NOTES = Path(__file__).parent / "data" / "notes.md"
server = MCPServer("notes")


def load() -> list[str]:
    return NOTES.read_text(encoding="utf-8").splitlines()


def save(lines: list[str]) -> None:
    NOTES.write_text("\n".join(lines) + "\n", encoding="utf-8")


@server.tool()
def read_notes() -> str:
    """Return the user's notes file, with line numbers."""
    return "\n".join(f"{i}: {line}" for i, line in enumerate(load(), 1))


@server.tool()
def add_item(text: str) -> str:
    """Add a new item to the end of the notes."""
    lines = load()
    lines.append(f"- {text}")
    save(lines)
    return f"Added: {text}"


@server.tool()
def cross_off(line_number: int) -> str:
    """Cross off (strike through) the item on this line number."""
    lines = load()
    if not 1 <= line_number <= len(lines):
        return f"No line {line_number}. The notes have {len(lines)} lines."
    line = lines[line_number - 1]
    if line.startswith("- ~~"):
        return f"Already crossed off: {line}"
    lines[line_number - 1] = f"- ~~{line.removeprefix('- ')}~~"
    save(lines)
    return f"Crossed off: {line}"


if __name__ == "__main__":
    server.run()