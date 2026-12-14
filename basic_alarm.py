"""The most basic talking alarm: soft chimes that get louder, then a conversation until you're up.

    python basic_alarm.py 07:00 --person jordan
    python basic_alarm.py now --text              # try it now by typing instead of talking

API keys and WAKE_MODEL are read from a .env file next to this script (copy .env.example).
Pick any model with WAKE_MODEL, e.g. anthropic:claude-opus-5-5 (default), openai:<model>, ollama:<model>.
"""
import argparse
import datetime
import os
import pathlib
import threading
import time

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent

# Must run before the Agent is created, so the provider finds its API key.
load_dotenv(pathlib.Path(__file__).parent / ".env")


# ------------------------------------------------------------------ the brain

class Turn(BaseModel):
    say: str = Field(description="The next thing to say out loud: one or two short sentences.")
    awake: bool = Field(description="True only once they've answered clearly and are getting up.")


agent = Agent(
    os.getenv("WAKE_MODEL", "anthropic:claude-opus-5-5"),
    output_type=Turn,
    instructions=(
        "You are a talking alarm clock, speaking out loud to someone who is half asleep. "
        "Get them genuinely awake with a short, friendly conversation. "
        "Use one or two short sentences per turn. Ask open questions about their day, never yes/no. "
        "Start soft and get a little firmer each time they mumble, stay silent or ask for more time. "
        "Never invent urgency. Only set awake=true after at least two clear answers; "
        "then say a short send-off."
    ),
)


# ------------------------------------------------------------------ ears, mouth, chime

class Voice:
    def __init__(self, text_mode: bool):
        self.text_mode = text_mode
        if not text_mode:
            from RealtimeSTT import AudioToTextRecorder
            from RealtimeTTS import SystemEngine, TextToAudioStream

            # Load both now so they're ready the moment the alarm goes off.
            self.ears = AudioToTextRecorder(model="small.en", language="en", spinner=False,
                                            post_speech_silence_duration=0.8)
            self.mouth = TextToAudioStream(SystemEngine())

    def chime(self, volume: float) -> None:
        """A soft bell. volume goes from 0.0 to 1.0."""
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
        if self.text_mode:
            print(f"🔊 {text}")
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
            return (self.ears.text() or "").strip()
        finally:
            stop.cancel()


# ------------------------------------------------------------------ the alarm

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


def wake(voice: Voice, about_them: str) -> None:
    # 1. Gradual start: soft chimes, louder each time, about a minute in total.
    for volume in (0.05, 0.1, 0.2, 0.35, 0.5):
        voice.chime(volume)
        if not voice.text_mode:
            time.sleep(10)

    # 2. Talk until they're up.
    history = []
    prompt = (
        f"The alarm just went off. It is {datetime.datetime.now():%A %H:%M}.\n"
        f"About them:\n{about_them}\n\n"
        "Greet them softly by name, tell them the time and what's on today."
    )
    for _ in range(30):
        result = agent.run_sync(prompt, message_history=history)
        history = result.all_messages()
        turn = result.output

        voice.say(turn.say)
        if turn.awake:
            return

        heard = voice.listen()
        if heard:
            prompt = f'They said: "{heard}"'
        else:
            voice.chime(0.8)  # silence gets a louder chime
            prompt = "[No answer. They may have fallen back asleep.]"

    voice.say("I'll keep ringing until you're up.")
    while True:
        voice.chime(1.0)
        if voice.text_mode:
            return
        time.sleep(5)


def main() -> None:
    parser = argparse.ArgumentParser(description="A talking alarm that keeps you company until you're up.")
    parser.add_argument("time", help='alarm time as HH:MM, or "now"')
    parser.add_argument("--person", help="folder under examples/, e.g. jordan")
    parser.add_argument("--text", action="store_true", help="type instead of talking (for testing)")
    args = parser.parse_args()

    voice = Voice(text_mode=args.text)
    about_them = read_person(args.person)
    wait_until(args.time)
    wake(voice, about_them)


if __name__ == "__main__":
    main()
