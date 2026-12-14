"""A talking alarm that reads your to-do list, gives real snoozes, and gets meaner when you stall.

    python basic_alarm.py 07:00 --person jordan               # real alarm, mic + speaker
    python basic_alarm.py now --text --person jordan          # type instead of talking
    python basic_alarm.py now --text --speak --person jordan  # it talks out loud, you type (no mic)

Options: --budget 15 (total snooze minutes before pushback), --max-level 3 (roast ceiling, 0-3).
In --text mode, snooze minutes pass as seconds so you can test quickly.

How it works: YOUR CODE decides what happens (snooze or not, how angry, when it's over).
The AI only writes the words for each moment. If the AI fails, canned lines are used.

API keys and WAKE_MODEL are read from a .env file next to this script (copy .env.example).
"""
import argparse
import datetime
import os
import pathlib
import re
import threading
import time

from dotenv import load_dotenv
from pydantic_ai import Agent

# Must run before the Agent is created, so the provider finds its API key.
load_dotenv(pathlib.Path(__file__).parent / ".env")


# ------------------------------------------------------------------ settings

HARD_STOP_MINUTES = 30  # after this, stop talking and just ring loudly

LEVELS = {
    0: "Direct and energetic. Lead with the time and the to-dos. No small talk.",
    1: "Firm and impatient, like a coach. Short sentences. 'Okay bruh, get up.'",
    2: "Sarcastic and disappointed. Point out what they're about to miss or fail.",
    3: "Full ragebait. Roast their stalling hard, use their own goals and plans against them.",
}

CANNED = {  # used if the AI is slow or down, so the alarm never goes silent
    0: "It's {time}. You have things to do today. Get up.",
    1: "Okay, it's {time}. That's enough. Get up now.",
    2: "Still in bed at {time}? Your to-do list isn't doing itself.",
    3: "It's {time} and you're STILL lying there. Get. Up.",
}


# ------------------------------------------------------------------ the AI: only writes lines

agent = Agent(
    os.getenv("WAKE_MODEL", "anthropic:claude-haiku-5-5"),
    output_type=str,
    instructions=(
        "You write the lines for a talking alarm clock. They are read out loud to someone in bed. "
        "Write ONLY the words to say: one or two short sentences, no quotes, no stage directions. "
        "Always be specific: use their name, the time, and real items from their calendar and to-dos. "
        "Use the tone level you are given. Your job is to make them feel the pressure of their day. "
        "You never decide snoozes or when the alarm ends; you are told what just happened. "
        "Roast the behaviour (stalling, skipping plans), never their looks, identity, health or family."
    ),
)


def line(situation: str, level: int, about_them: str) -> str:
    """Ask the AI for the next line. Falls back to a canned line if anything goes wrong."""
    now = f"{datetime.datetime.now():%H:%M}"
    prompt = (
        f"It is {datetime.datetime.now():%A %H:%M}.\n"
        f"Tone level {level}: {LEVELS[level]}\n"
        f"What just happened: {situation}\n\n"
        f"About them:\n{about_them}"
    )
    try:
        return agent.run_sync(prompt).output.strip()
    except Exception as err:  # no internet, bad key, etc.
        print(f"(AI failed: {err}; using a canned line)")
        return CANNED[level].format(time=now)


# ------------------------------------------------------------------ understanding replies (code, not AI)

NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "five": 5, "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30}


def parse_intent(heard: str) -> tuple[str, int]:
    """Turn a reply into (intent, minutes). Intents: snooze, awake, stop, unknown."""
    text = heard.lower()
    if re.search(r"\bstop (the )?alarm\b", text):
        return "stop", 0
    if re.search(r"\b(i'?m up|im up|i am up|getting up|i'?m awake|okay okay|alright i'?m)\b", text):
        return "awake", 0
    if re.search(r"\b(more|snooze|later|longer|min|mins|minutes|sleep|wait)\b", text):
        number = re.search(r"\d+", text)
        if number:
            return "snooze", int(number.group())
        for word, value in NUMBER_WORDS.items():
            if re.search(rf"\b{word}\b", text):
                return "snooze", value
        return "snooze", 5  # "just a bit longer" with no number
    return "unknown", 0


# ------------------------------------------------------------------ ears, mouth, chime

class Voice:
    def __init__(self, text_mode: bool, speak: bool = False):
        self.text_mode = text_mode
        self.speak = speak
        if not text_mode:
            from RealtimeSTT import AudioToTextRecorder
            from RealtimeTTS import SystemEngine, TextToAudioStream

            # Load both now so they're ready the moment the alarm goes off.
            self.ears = AudioToTextRecorder(model="small.en", language="en", spinner=False,
                                            post_speech_silence_duration=0.8)
            self.mouth = TextToAudioStream(SystemEngine())

    def chime(self, volume: float) -> None:
        """A bell. volume goes from 0.0 to 1.0."""
        if self.text_mode:
            print(f"🔔 chime at {volume:.0%}")
            return
        import numpy as np
        import pyaudio

        rate = 44100
        t = np.linspace(0, 1.5, int(rate * 1.5), endpoint=False)
        bell = np.sin(2 * np.pi * 660 * t) * np.exp(-3 * t)  # 660 Hz tone that fades out
        pa = pyaudio.PyAudio()
        out = pa.open(format=pyaudio.paFloat32, channels=1, rate=rate, output=True)
        out.write((bell * volume).astype(np.float32).tobytes())
        out.close()
        pa.terminate()

    def say(self, text: str) -> None:
        print(f"🔊 {text}")
        if self.text_mode:
            if self.speak:
                import pyttsx3
                engine = pyttsx3.init()  # fresh each time: on Windows a reused engine can go silent
                engine.say(text)
                engine.runAndWait()
                engine.stop()
            return
        self.mouth.feed(text)
        self.mouth.play()  # waits until finished, so we don't hear ourselves

    def listen(self, timeout: float = 12) -> str:
        """What they said, or '' if they stayed silent."""
        if self.text_mode:
            return input("🎤 you: ").strip()
        stop = threading.Timer(timeout, self.ears.abort)
        stop.start()
        try:
            heard = (self.ears.text() or "").strip()
            print(f"🎤 heard: {heard!r}")
            return heard
        finally:
            stop.cancel()

    def wait_minutes(self, minutes: int) -> None:
        """Snooze. In text mode, minutes pass as seconds so testing is quick."""
        print(f"💤 snoozing {minutes} min" + (" (as seconds, for testing)" if self.text_mode else ""))
        time.sleep(minutes if self.text_mode else minutes * 60)


# ------------------------------------------------------------------ the alarm: the decisions live here

def wake(voice: Voice, about_them: str, budget: int, max_level: int) -> None:
    started = time.monotonic()
    level = 0
    snoozed = 0  # minutes used so far

    # 1. One chime, then straight into the to-do list. The pressure starts immediately.
    voice.chime(0.6)
    voice.say(line("The alarm just went off. Greet them by name, say the time, and list today's "
                   "to-dos and first events right away.", level, about_them))

    while (time.monotonic() - started) / 60 < HARD_STOP_MINUTES:
        heard = voice.listen()
        intent, minutes = parse_intent(heard) if heard else ("silent", 0)
        print(f"   [intent={intent} minutes={minutes} level={level} snoozed={snoozed}/{budget}]")

        if intent == "stop":
            voice.say("Alarm stopped.")
            return

        if intent == "awake":
            # 2. Verify: make them prove it with a real answer about their day.
            voice.say(line("They say they're up. Don't believe it yet: demand they tell you "
                           "the first thing they're doing today.", level, about_them))
            answer = voice.listen()
            if len(answer.split()) >= 3 and parse_intent(answer)[0] != "snooze":
                voice.say(line(f'They answered: "{answer}". They passed. Give a short, punchy '
                               "send-off and one reminder for the day.", level, about_them))
                return
            level = min(level + 1, max_level)
            voice.say(line("They claimed to be up but couldn't answer. Call it out.", level, about_them))
            continue

        if intent == "snooze" and snoozed + minutes <= budget:
            # 3. Inside the budget: grant it, then come back firmer.
            snoozed += minutes
            voice.say(line(f"They asked for {minutes} more minutes and you are granting it "
                           f"({budget - snoozed} minutes of snooze left after this). Remind them "
                           "what's waiting.", level, about_them))
            voice.wait_minutes(minutes)
            level = min(level + 1, max_level)
            voice.chime(0.8)
            voice.say(line(f"The {minutes}-minute snooze is over. Wake them again and hit the "
                           "to-dos harder.", level, about_them))
            continue

        if intent == "snooze":
            # 4. Past the budget: refuse and push back.
            level = min(max(level, 2) + 1, max_level)
            voice.say(line(f'They asked for more sleep ("{heard}") but already used {snoozed} of '
                           f"{budget} snooze minutes. REFUSE. Argue back and push the stakes of "
                           "their day.", level, about_them))
            continue

        # 5. Silence or mumbling: escalate.
        level = min(level + 1, max_level)
        voice.chime(0.9)
        what = "Silence, they may have fallen back asleep." if not heard else f'They mumbled: "{heard}".'
        voice.say(line(what + " Escalate.", level, about_them))

    # 6. Hard stop: no more talking, just ring.
    voice.say(f"{HARD_STOP_MINUTES} minutes is enough. I'm just going to ring now.")
    while True:
        voice.chime(1.0)
        if voice.text_mode:
            return
        time.sleep(5)


# ------------------------------------------------------------------ setup

def wait_until(alarm: str) -> None:
    if alarm == "now":
        return
    hour, minute = map(int, alarm.split(":"))
    now = datetime.datetime.now()
    ring_at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if ring_at <= now:
        ring_at += datetime.timedelta(days=1)
    print(f"Alarm set for {ring_at:%a %H:%M}. Sleep well.")
    time.sleep((ring_at - now).total_seconds())


def read_person(person: str | None) -> str:
    if not person:
        return "(no profile given)"
    folder = pathlib.Path(__file__).parent / "examples" / person
    return "\n\n".join(f"--- {f.name} ---\n{f.read_text()}" for f in sorted(folder.iterdir()) if f.is_file())


def main() -> None:
    parser = argparse.ArgumentParser(description="A talking alarm that won't let you stay in bed.")
    parser.add_argument("time", help='alarm time as HH:MM, or "now"')
    parser.add_argument("--person", help="folder under examples/, e.g. jordan")
    parser.add_argument("--text", action="store_true", help="type instead of talking (for testing)")
    parser.add_argument("--speak", action="store_true", help="with --text: say lines out loud (no mic needed)")
    parser.add_argument("--budget", type=int, default=15, help="total snooze minutes before pushback")
    parser.add_argument("--max-level", type=int, default=3, choices=[0, 1, 2, 3], help="roast ceiling")
    args = parser.parse_args()

    voice = Voice(text_mode=args.text, speak=args.speak)
    about_them = read_person(args.person)
    wait_until(args.time)
    wake(voice, about_them, args.budget, args.max_level)


if __name__ == "__main__":
    main()