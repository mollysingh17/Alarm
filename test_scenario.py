import asyncio
import builtins
import shutil
from datetime import date
from pathlib import Path
from agent import chat, make_agent

DATA = Path("test_data")

# Each day: the date, what you say, and what the files should look like after.
# Checks are (word, want). want is "gone", "crossed", "open", or text the line must contain.
SCENARIO = [
    {
        "day": "2026-12-16",
        "say": [
            "ok so i gym every other day starting today, class mon wed fri, laundry sundays, and i read 20 mins every night",
            "dinner w sam tmrw 7pm, chem lab report due friday, math hw due tmrw, dentist next friday",
            "actually dinner got moved to saturday",
            "done reading",
            "wait nvm i didnt read yet",
            "cross off gym and class",
        ],
        "notes": [("dinner", "Dec 19"), ("chem", "Dec 18"), ("math", "Dec 17"), ("dentist", "Dec 25"),
                  ("gym", "crossed"), ("class", "crossed"), ("read", "open")],
        "routines": [("gym", "every other day"), ("class", "mon"), ("laundry", "sun"), ("read", "daily")],
    },
    {
        "day": "2026-12-17",
        "say": ["finished math hw and skipping reading tonight", "add an extra gym session today"],
        "notes": [("math", "crossed"), ("read", "crossed"), ("gym", "Dec 17"), ("class", "gone")],
    },
    {
        "day": "2026-12-18",
        "say": ["chem lab got pushed to monday", "what's my weekend look like?"],
        "notes": [("math", "gone"), ("chem", "Dec 21"), ("gym", "Dec 18"), ("class", "Dec 18"), ("read", "Dec 18")],
    },
    {
        "day": "2026-12-21",
        "say": ["i stopped doing laundry", "im sick cancel everything today"],
        "notes": [("dinner", "gone"), ("class", "crossed"), ("read", "crossed"), ("gym", "gone")],
        "routines": [("laundry", "gone")],
    },
    {
        "day": "2026-12-22",
        "say": [],
        "notes": [("gym", "Dec 22"), ("read", "Dec 22"), ("class", "gone"), ("dentist", "Dec 25")],
    },
]


def fake_typing(messages):
    queue = iter(messages + ["quit"])

    def fake_input(prompt=""):
        text = next(queue)
        print(prompt + text)
        return text

    builtins.input = fake_input


def check(path: Path, checks) -> list[str]:
    lines = path.read_text(encoding="utf-8").lower().splitlines() if path.exists() else []
    failures = []
    for word, want in checks:
        matches = [line for line in lines if word in line]
        if want == "gone":
            ok = not matches
        elif want == "crossed":
            ok = any(line.startswith("- ~~") for line in matches)
        elif want == "open":
            ok = any(not line.startswith("- ~~") for line in matches)
        else:
            ok = any(want.lower() in line for line in matches)
        if not ok:
            failures.append(f"{path.name}: '{word}' should be {want}, found {matches or 'nothing'}")
    return failures


def main():
    shutil.rmtree(DATA, ignore_errors=True)
    all_failures = []
    for step in SCENARIO:
        print(f"\n===== {step['day']} =====")
        fake_typing(step["say"])
        asyncio.run(chat(make_agent(date.fromisoformat(step["day"]), str(DATA))))
        failures = check(DATA / "notes.md", step.get("notes", []))
        failures += check(DATA / "routines.md", step.get("routines", []))
        for f in failures:
            print("  FAIL", f)
        all_failures += [f"{step['day']} {f}" for f in failures]

    print("\n===== RESULT =====")
    print("\n".join(all_failures) if all_failures else "All checks passed")


if __name__ == "__main__":
    main()