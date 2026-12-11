---
name: portrait-forge
description: Crop, resize and file Altars of Eternity character portraits with the portrait-forge CLI (dialog images, wiki portraits, originals). Use when asked to process, export, re-export, crop, resize or file character art, list characters and their heights, find where portraits live, or tidy the character image folders.
---

# Portrait Forge

`portrait-forge` is a global CLI (npm-linked from `D:\AoE\Tools\portrait-forge`). It turns hi-res transparent character art into game dialog images and wiki portraits. Run `portrait-forge help` for every flag; settings come from the package's `.env`, and a flag (e.g. `--output`) overrides it for one run.

Portrait Intake (`D:\AoE\Tools\portrait-intake`, the Electron app) calls the same commands, so anything here matches what the app does.

## Where things go

Run `portrait-forge folders --json` instead of assuming paths; Ryan moves folders around.

- **Originals**: `<originals>/<Character>/<Tag>.png`, the full-size art (cropped, not resized).
- **Dialog images**: `<output>/<Character>/<Tag>.png`, height from the character's lore page: `300 + (inches − 25) × 370/65` px, inches clamped to 25–90.
- **Wiki portrait**: `<wiki-root>/public/<the portrait link in the lore page>`, e.g. `assets/characters/main/lysa-fen_default.png`, 900 px tall. Only the `default` tag goes to the wiki.
- `<Character>` is the folder name from the lore H1 (`LysaFen`, `RowanKest` for "Captain Rowan Kest", `Miravello` for `Miravello ("Miro")`).
- `<Tag>` is capitalized: `Default.png`, `Angry.png`, `Very-angry.png`. Tags themselves are lowercase (`--tag angry`).

## Commands

| Task | Command |
| --- | --- |
| Characters, groups, folders and heights | `portrait-forge characters` (`--json` for data) |
| Where Forge reads and writes | `portrait-forge folders --json` |
| See where an export would write, and what it would replace | `portrait-forge process <file> --character <name> --tag <tag> --dry-run` |
| Export dialog + wiki | `portrait-forge process <file> --character <name> --tag <tag>` |
| Export dialog only | add `--targets dialog` |
| Character has no height in the lore | add `--height <inches>` (ask Ryan for the number; never guess) |
| Trim clear space (under 15% opacity) from left, right and top | `portrait-forge crop <file>` |
| Process everything in INPUT_DIR and archive the originals | `portrait-forge` (batch; prompts for missing heights) |
| Plan renames into `<Character>/<Tag>.png` in OUTPUT_DIR | `portrait-forge tidy` |
| Stop the windowless ComfyUI that Forge started | `portrait-forge stop-comfy` |

`--character` accepts the slug (`lysa-fen`), the name (`"Lysa Fen"`) or the folder (`LysaFen`). Without `--character`/`--tag`, they come from a `<slug>_<tag>.png` filename or a `<Character>/<Tag>.png` path.

## Before running

- **`process` and batch use ComfyUI and start it if needed.** They use only Forge's own windowless server (port 8011, `COMFYUI_SERVER=own`), never Comfy Desktop, starting it if needed and leaving it running. The first start can take about a minute, so allow a long timeout. `portrait-forge stop-comfy` stops only Forge's server. If starting fails, read `%LOCALAPPDATA%\portrait-forge\comfy\comfy.log`; if a path has moved, the error names the `.env` setting to update.
- A "restart ComfyUI" error means the `AoEPortraitResize` node changed and hasn't been reloaded: run `stop-comfy` so the next export starts a fresh server. `crop`, `characters`, `folders`, `tidy` and `--dry-run` don't use ComfyUI.
- **Exports overwrite.** Run `--dry-run` first: it reports `dialogExists` / `wikiExists`. If something would be replaced, tell Ryan which files before exporting, unless he asked for the overwrite.
- **`crop` rewrites the file in place.** Run it only on files Ryan pointed at, or on a copy. Ryan crops the older originals himself, so don't crop the originals folder in bulk.
- **`tidy --apply` moves files.** Show the dry-run plan and get a yes first. Never point it at the originals folder (`--output <originals>`) without asking.
- To try things out, write to a scratch folder: `--output <scratch> --wiki-root <scratch>`. The lore still comes from `WIKI_DIR` in `.env`, so heights and names stay real.
- Don't commit the wiki repo; new wiki portraits show up in its `git status` for Ryan to review.

## Reading results

`process --json` and `crop --json` print one JSON line per image:

- process: `{ ok, file, character, folder, tag, dialogPath, wikiPath, skipped }` (with `--dry-run` also `dialogExists`, `wikiExists`)
- crop: `{ ok, file, cropped, transparent, width, height, originalWidth, originalHeight }`; `cropped: false` means there was nothing to trim, and `transparent: false` means the background is solid
- failures: `{ ok: false, file, error }`, and the exit code is 1

To check an export, compare the dialog height with the formula above (Lysa Fen, 67 in → 539 px) and confirm the wiki image is 900 px tall.
