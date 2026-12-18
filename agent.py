import asyncio
import sys
from datetime import date
from dotenv import load_dotenv
from fastmcp.client.transports import StdioTransport
from pydantic_ai import Agent
from pydantic_ai.mcp import MCPToolset

load_dotenv()

MODEL = "anthropic:claude-haiku-5-5"

INSTRUCTIONS = """Today is {today:%A, %b %d %Y}. When calling clear_expired, use {today:%Y-%m-%d}.
You manage the user's notes and routines with your tools. Keep replies short.
Never make up items or dates. If you don't know, say so.

Notes:
- Every item ends with its date, like (Dec 16). Only add the year if the user says one, like (Jan 3 2028). Work out relative dates yourself ("next friday" = the Friday of next week) and say which date you used.
- The notes are one list for all days. "Today's list" is the items dated today. To move an item to another day, change its date and it will show up that day.
- Cross off finished items. To un-cross, edit it back to plain text.
- During the chat, only delete when the user says delete or remove. Old items get cleaned up automatically at the start of the next chat.
- If it's unclear which item they mean, ask.

Routines:
- Repeating things ("gym every day", "laundry on sundays") go in routines with add_routine, not the notes.
- "Every other day" routines include their start date, like (every other day from Dec 16).
- When the user adds a routine that falls on today, also add today's copy with add_item right away.
- "Skip", "cancel" or "not doing X today" means cross off today's item. That never changes the routine.
- One-off plans for specific days ("gym mon thu fri this week") are normal dated items.

At the start of each chat:
1. Read the routines and notes.
2. Any unfinished task from a past day gets its date changed to today, except events (like a dinner) and items that match a routine. Those just expire.
3. Call clear_expired.
4. For each routine that falls on today and isn't already on today's list, use add_item to add it, like gym (Dec 18). Never call add_routine during this check.
5. Say what you moved, removed and added, then show today's list."""


def make_agent(today: date, data_dir: str = "data") -> Agent:
    notes = MCPToolset(StdioTransport(sys.executable, ["-m", "notes_mcp.server", data_dir]))
    return Agent(MODEL, toolsets=[notes], instructions=INSTRUCTIONS.format(today=today))


def show_tool_calls(result):
    for m in result.new_messages():
        for p in m.parts:
            if p.part_kind == "tool-call":
                print("  [tool]", p.tool_name, p.args)


async def chat(agent: Agent):
    async with agent:
        result = await agent.run("Start of chat: do the routine check, then show me today's list.")
        history = result.all_messages()
        show_tool_calls(result)
        print("agent:", result.output)
        while True:
            text = input("you: ")
            if text.lower() in ("quit", "exit"):
                break
            result = await agent.run(text, message_history=history)
            history = result.all_messages()
            show_tool_calls(result)
            print("agent:", result.output)


if __name__ == "__main__":
    asyncio.run(chat(make_agent(date.today())))