"""Wait for Ryan's "Ask Claude" button in KE.Editor (see KE.Editor/docs/claude-control.md, Signals).

Touches <temp>/KE.Editor/ClaudeSignals/listening every few seconds (the editor shows a green dot while it is fresh),
and exits as soon as look.json exists: prints its JSON on one line, renames it to look.handled.json (so the editor's
next seq counts on from it), and stops. Run it with Bash run_in_background; its exit wakes Claude. A press made while
nothing was waiting is found straight away by the next run. Standard library only.

    python wait_look.py [--folder DIR] [--beat SECONDS]
"""
import argparse
import json
import os
import sys
import tempfile
import time

DEFAULT_FOLDER = os.path.join(tempfile.gettempdir(), "KE.Editor", "ClaudeSignals")
BEAT_SECONDS = 3.0
POLL_SECONDS = 0.5


def touch(path):
    with open(path, "a"):
        pass
    os.utime(path, None)


def take(folder):
    """The pending signal as a dict, renamed to look.handled.json; None when there is none (or it can't be read yet)."""
    look = os.path.join(folder, "look.json")
    if not os.path.exists(look):
        return None
    try:
        with open(look, encoding="utf-8-sig") as f:
            signal = json.load(f)
    except (OSError, ValueError):
        return None  # mid-rename or locked: try again on the next poll
    os.replace(look, os.path.join(folder, "look.handled.json"))
    return signal


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", default=DEFAULT_FOLDER)
    parser.add_argument("--beat", type=float, default=BEAT_SECONDS)
    args = parser.parse_args()

    os.makedirs(args.folder, exist_ok=True)
    heartbeat = os.path.join(args.folder, "listening")
    last_beat = 0.0
    while True:
        now = time.monotonic()
        if now - last_beat >= args.beat:
            touch(heartbeat)
            last_beat = now
        signal = take(args.folder)
        if signal is not None:
            print("ASK-CLAUDE " + json.dumps(signal, ensure_ascii=False))
            return 0
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    sys.exit(main())
