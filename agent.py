import asyncio
from pathlib import Path
from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.mcp import MCPToolset

load_dotenv()

agent = Agent(
    "anthropic:claude-haiku-5-5",
    toolsets=[MCPToolset(Path("notes_server.py"))],
    instructions="You help the user manage their notes. Use your tools to read, add, and cross off items. If it's unclear which item they mean, ask.",
)

async def main():
    history = []
    async with agent:
        while True:
            text = input("you: ")
            if text.lower() in ("quit", "exit"):
                break
            result = await agent.run(text, message_history=history)
            history = result.all_messages()
            print("agent:", result.output)


asyncio.run(main())
