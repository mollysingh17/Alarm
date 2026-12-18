import asyncio
import sys
from datetime import date
from agent import chat, make_agent

# Pretend it's another day, using test_data/ so your real notes stay untouched.
# Usage: python test_days.py 2026-12-17
day = date.fromisoformat(sys.argv[1])
asyncio.run(chat(make_agent(day, "test_data")))