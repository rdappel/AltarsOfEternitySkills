---
name: map-check
description: Check an Altars of Eternity map in Ryan's editor for known tile mistakes (so far, cliff edges on an upper layer without the grass that hides characters walking under them), fix the sure ones, and tag them; or say no errors were found. Use when Ryan asks to check, lint or verify a map, or types /map-check <Map>.
---

# Map check

Checks one map open in Ryan's KE.Editor (through Claude Control) for known mistakes, fixes the sure ones live, and
points at everything with Claude Tags. The map-building skill's rules apply: read its Hard rules first
(`C:\Users\Ryan\.claude\skills\map-building\SKILL.md`). In particular: never save, send edits only through
`mapio.safe_batch` (the script does), and stop if control is off (exit code 3) or the edit prompt is declined.

## Run it
1. The map: the one Ryan names. With none named, the active map (`EC map.selection` -> `map`).
2. Report first: `python "C:/Users/Ryan/.claude/skills/map-check/scripts/check_map.py" <Map>`. It prints JSON per
   check: `fix` (groups of cells it is sure about, as boxes) and `unsure` (cells with a reason).
3. Nothing in either: tell Ryan "no errors found on <Map>" (name the checks run) and stop.
4. Fix: the same command with `--fix`. It sends the sure fixes as one atomic batch (one Ctrl+Z) and reports what it
   protected (cells Ryan edited) or skipped (cells that changed meanwhile). Never fix the unsure ones.
5. Tag, with `EC claudeTag.show` (at most 32 tags a map, 64 boxes a tag, labels at most 40 characters):
   - **cyan** for what was fixed: one tag per check, its boxes from `fix`, label like `fixed: cliff cover (12)`;
   - **magenta** for unsure: one tag per spot or close group, label starting with a question number, e.g.
     `845 cliff cover: tree under edge?`.
6. Render the fixed areas (`render.map ... collision=false`) and look before reporting; if a fix looks wrong, undo it
   with a follow-up `safe_batch` and tag it magenta instead.
7. Report in plain language: per check, how many cells were fixed and where (refer to the tags), what was skipped,
   and the numbered questions for the magenta tags, each with a recommendation.

## The checks (`scripts/check_map.py`)
- **cliff-cover** (Ryan, EmberfallCenter, 2026-12-10): a north cliff edge (Exterior 6/7/8/13/14/15/16, plus the inner
  corners 45/46 on that line) drawn on an upper layer (Layer 2, 3, ...) needs grass (Exterior 0) on the same layer in
  the cell under it, and an inner corner also in the cell diagonally inward below it. Without it, characters walking
  under the cliff on a lower layer show their feet below the edge. The rule reproduces Ryan's own fix exactly.
  Already covered: any **full opaque piece** in that cell on the edge's layer or a layer under it (not Background):
  grass 0, side edges 11/12, face tops 17-23, inner corners 48/49. Grass over those hides Ryan's corner pieces
  (AldermereNorth, 2026-12-10, his yellow tags). A cell with only a decoration (another tileset, e.g. Tileset2 plants)
  gets grass under the decoration, and an inner corner 45/46 with no grass under it gets grass under it (HaleHomeExterior
  846/847): sure fixes. Unsure: the cell holds some other Exterior piece.

## Adding a check
When Ryan shows a new kind of mistake: snapshot the area (`mapio.read` to JSON), let him fix it, diff, and write the
rule so it reproduces his fix exactly before adding it here and to `check_map.py`. Record the rule in
`AltarsOfEternity/docs/MAP_AUTHORING_RULES.md` too.
