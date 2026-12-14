agent prompt: ai voice assistance that using speech to verbally engage the user into waking up

The app is a talking alarm that has a conversation with you until you are actually up. At alarm time it says the time, reads your to-do list and habits ("Hi Molly, it's 10 AM. You have xyz and the gym today"), listens for your reply, and reacts. "5 more mins" gets a real snooze, but each snooze makes the next round firmer, and eventually the app switches to roast mode. Once you are up, it plays a morning briefing such as NPR news or topics from your profile.

## Setup

**Linux or macOS**, one command:

```bash
./setup.sh
```

This installs the audio libraries (it asks for your password for `sudo`), creates a Python environment in `.venv`, installs the packages, asks for your Anthropic API key and saves it to `.env`, then checks that your mic and speaker are found. It's safe to run again.

Options: `./setup.sh --no-system` skips the system packages; `./setup.sh --gpu` installs the CUDA build of PyTorch instead of the smaller CPU build.

Then:

```bash
source .venv/bin/activate
python basic_alarm.py now --text --person jordan   # try it by typing
python basic_alarm.py 07:00 --person jordan        # real alarm, by voice
```

### Manual setup (Windows, or if the script doesn't work for you)

1. Install Python 3.10 or newer.
2. Install the audio libraries: PortAudio and espeak-ng (Linux: `portaudio19-dev espeak-ng`; macOS: `brew install portaudio`; Windows needs nothing extra).
3. Create the environment and install the packages:
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and fill in your API key. `.env` is git-ignored, so never commit it.

### Using a different model

Set `WAKE_MODEL` in `.env`, e.g. `openai:<model>` with `OPENAI_API_KEY`, or `ollama:<model>` to run a local model without any key.
