"""Reads a person's calendar.ics, todos.md and profile.yaml from data/<name>/ or examples/<name>/.

    python inputs.py show jordan --date 2026-12-17
    python inputs.py sync molly
"""
import argparse
import datetime
import os
import pathlib
import re
import urllib.request
from zoneinfo import ZoneInfo

import recurring_ical_events
import yaml
from dotenv import load_dotenv
from icalendar import Calendar

HERE = pathlib.Path(__file__).parent
load_dotenv(HERE / ".env")


def person_folder(name):
    for base in ("data", "examples"):
        folder = HERE / base / name
        if folder.is_dir():
            return folder
    raise SystemExit(f"No folder for '{name}'. Make data/{name}/")


def load_profile(folder):
    path = folder / "profile.yaml"
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def timezone_of(profile):
    name = profile.get("timezone")
    return ZoneInfo(name) if name else None


# ---------------------------------------------------------------- calendar.ics

def events_on(folder, day, tz):
    path = folder / "calendar.ics"
    if not path.exists():
        return []
    calendar = Calendar.from_ical(path.read_bytes())
    start = datetime.datetime.combine(day, datetime.time.min, tzinfo=tz)
    end = start + datetime.timedelta(days=1)

    events = []
    # recurring_ical_events expands repeating events (every Mon/Wed...) into real dates
    for event in recurring_ical_events.of(calendar).between(start, end):
        begins = event["DTSTART"].dt
        finishes = event["DTEND"].dt if "DTEND" in event else None
        all_day = not isinstance(begins, datetime.datetime)
        if not all_day and tz is not None:
            begins = begins.astimezone(tz)
            if isinstance(finishes, datetime.datetime):
                finishes = finishes.astimezone(tz)
        events.append({
            "title": str(event.get("SUMMARY", "(no title)")),
            "start": begins,
            "end": finishes,
            "all_day": all_day,
            "where": str(event.get("LOCATION", "")),
            "note": str(event.get("DESCRIPTION", "")),
        })
    return sorted(events, key=lambda e: (0, e["start"]) if e["all_day"] else (1, e["start"]))


def describe(event, day):
    if event["all_day"]:
        when = "all day"
    else:
        when = f"{event['start']:%H:%M}"
        if event["start"].date() != day:
            when = f"{event['start']:%a %H:%M}"
        if event["end"]:
            when += f"-{event['end']:%H:%M}"
    text = f"{when}  {event['title']}"
    if event["where"]:
        text += f" ({event['where']})"
    if event["note"]:
        text += f" [{event['note']}]"
    return text


# ---------------------------------------------------------------- todos.md

TODO_LINE = re.compile(r"^\s*[-*]\s*\[( |x|X)\]\s*(.+?)\s*(?:\(due (\d{4}-\d{2}-\d{2})\))?\s*$")


def load_todos(folder):
    path = folder / "todos.md"
    if not path.exists():
        return []
    todos = []
    for line in path.read_text(encoding="utf-8").splitlines():
        match = TODO_LINE.match(line)
        if match:
            done, text, due = match.groups()
            todos.append({
                "text": text,
                "done": done.lower() == "x",
                "due": datetime.date.fromisoformat(due) if due else None,
            })
    return todos


def todos_for(day, todos, limit=6):
    week = day + datetime.timedelta(days=7)

    def rank(t):
        if t["due"] is None:
            return (2, datetime.date.max)
        return (0 if t["due"] <= day else 1, t["due"])

    lines = []
    for t in sorted((t for t in todos if not t["done"]), key=rank):
        if t["due"] and t["due"] > week:
            continue
        if t["due"] is None:
            label = ""
        elif t["due"] < day:
            label = f" (OVERDUE, was due {t['due']:%a %d %b})"
        elif t["due"] == day:
            label = " (due TODAY)"
        else:
            label = f" (due {t['due']:%a %d %b})"
        lines.append(t["text"] + label)
    return lines[:limit]


# ---------------------------------------------------------------- what the alarm reads

def today_summary(name, day=None):
    folder = person_folder(name)
    profile = load_profile(folder)
    tz = timezone_of(profile)
    day = day or datetime.datetime.now(tz).date()

    events = events_on(folder, day, tz)
    todos = todos_for(day, load_todos(folder))
    parts = [
        f"Name: {profile.get('name', name)}",
        f"Day: {day:%A %d %B %Y}",
        "Calendar today:\n" + ("\n".join(f"- {describe(e, day)}" for e in events) or "- nothing scheduled"),
        "To-dos:\n" + ("\n".join(f"- {t}" for t in todos) or "- none"),
    ]
    if profile:
        parts.append("Profile:\n" + yaml.safe_dump(profile, sort_keys=False).strip())
    notes = folder / "notes.txt"
    if notes.exists():
        parts.append("Notes:\n" + notes.read_text(encoding="utf-8").strip())
    return "\n\n".join(parts)


# ---------------------------------------------------------------- sync: ICS link(s) -> calendar.ics

def sync(name):
    urls = [u.strip() for u in os.getenv("CALENDAR_ICS_URLS", "").split(",") if u.strip()]
    if not urls:
        raise SystemExit("Put your private ICS link(s) in .env as CALENDAR_ICS_URLS=https://...")
    folder = HERE / "data" / name
    folder.mkdir(parents=True, exist_ok=True)

    merged = Calendar()
    merged.add("prodid", "-//alarm app//sync//EN")
    merged.add("version", "2.0")
    seen_timezones = set()
    for url in urls:
        url = re.sub(r"^webcal://", "https://", url)
        with urllib.request.urlopen(url, timeout=30) as response:
            calendar = Calendar.from_ical(response.read())
        for part in calendar.subcomponents:
            if part.name == "VTIMEZONE":
                if str(part.get("TZID")) in seen_timezones:
                    continue
                seen_timezones.add(str(part.get("TZID")))
            if part.name in ("VTIMEZONE", "VEVENT"):
                merged.add_component(part)
    (folder / "calendar.ics").write_bytes(merged.to_ical())
    count = sum(1 for p in merged.subcomponents if p.name == "VEVENT")
    print(f"Saved {count} events from {len(urls)} calendar(s) to {folder / 'calendar.ics'}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["show", "sync"])
    parser.add_argument("name")
    parser.add_argument("--date", help="YYYY-MM-DD, default today")
    args = parser.parse_args()
    if args.command == "sync":
        sync(args.name)
    else:
        day = datetime.date.fromisoformat(args.date) if args.date else None
        print(today_summary(args.name, day))


if __name__ == "__main__":
    main()
