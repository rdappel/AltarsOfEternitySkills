---
name: listen
description: Turn the listener for the editor's Ask Claude button on or off ("/listen", "/listen off", "turn on the listener"). While on, each press of the button means "see the tags on that map".
---

# Listen for Ryan's Ask Claude button

Ryan's KE.Editor has an **Ask Claude** button in its status bar, shown while Claude Control is on. Pressing it writes
`%TEMP%\KE.Editor\ClaudeSignals\look.json` (KE.Editor `docs/claude-control.md`, Signals). The button shows a green
dot only while I'm listening.

The main session only: map agents never listen.

## `/listen` (or "turn on the listener")
1. Start the wait with Bash `run_in_background: true`:
   `python "C:/Users/Ryan/.claude/skills/map-building/scripts/wait_look.py"`
   If one is already running, don't start a second one.
2. Tell Ryan in one line that it's on.

## When the wait exits
It prints `ASK-CLAUDE {json}` with the map name. Handle it exactly as if Ryan had typed "see tags" for that map:
1. Use the **map-building** skill: read every User Tag on that map in list order, then look (render).
2. Do what the tags ask. Map edits go to a background agent, one per map, as the map-building rules say. Small
   questions get labelled Claude Tags and numbered questions with recommendations. Make no edits before he answers,
   unless the tags say to go ahead on a kind of task he has already approved.
3. **Start a new wait straight away**, before or while handling the press, so the green dot comes back. A press made
   while nothing was waiting is picked up by the next run.

If the wait exits with an error instead, say so, and don't restart it in a loop.

## `/listen off` (or "turn off the listener", "I'm done editing")
Stop the running wait (TaskStop on its background task id) and say it's off. Don't restart it until he asks.
