# notes-mcp

MCP server that lets the agent read and change the user's notes and routines.

- `server.py` starts the server and registers the tools
- `storage.py` reads and saves the files (`notes.md`, `routines.md`)
- `tools/notes.py` and `tools/routines.py` are the tools the agent can call

Run it with `python -m notes_mcp.server [data folder]` (default folder: `data`).