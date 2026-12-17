---
name: map-building
description: Build and edit Altars of Eternity maps in Ryan's running KE.Editor through Claude Control (EditorClient) - cliffs and levels, layers, worn cobblestone paths, buildings, trees and bushes, reading his User Tags and pointing with Claude Tags. Use when Ryan asks to work on a map, extend cliffs or elevation, add buildings, paths or decoration, look at what he tagged, or fix tiles on a map.
---

# Map building in Ryan's editor

I edit the map that is open in Ryan's editor, live, through `tools/EditorClient` (protocol: `KE.Editor/docs/claude-control.md`).
**How Ryan builds maps** (layers, levels, cliffs, tile ids, buildings, paths, decoration) is in
`C:\Users\Ryan\Desktop\Game Projects\RPG\AltarsOfEternity\docs\MAP_AUTHORING_RULES.md`. Read it before every map task
and add to it whenever Ryan teaches or approves something new. This skill is the *process*; that doc is the *rules*.

## Hard rules
- **Never overwrite Ryan's edits.** He edits between my turns (and sometimes while I work). Send edits only with
  `mapio.safe_batch(map, before, after)`: it keeps every cell he changed since my last write (ledger in
  `data/ledger/<map>.json`), re-reads each target cell just before sending and skips any that moved, and records what
  I wrote. Report what it protected or skipped. Change only the cells the task needs: never re-autotile a whole
  existing path/cliff when the task touches part of it; limit the plan to the footprint plus its edge cells.
- `safe_batch` records what the editor actually holds after each batch (it drops tiles hidden under an opaque tile),
  so those cells aren't mistaken for Ryan's edits later. If an older record still flags one of your own cells, check
  it (render) and, when it's yours, `mapio.seed_ledger(map, {layer: {cell: live}})`.
- **Never save.** Ryan saves. My edits form a `[Claude]` block; one atomic batch = one Ctrl+Z for him.
- **Collision only when Ryan asks** (a request or a tag), with the rules doc's section 2b method: houses (gable rect
  from ~3 rows below the top to the row above the door, door row split around the door, wings) and cliffs (circles,
  joining rects, dropping edges). Otherwise tiles and layers only; tell him where collision is needed. **No overlays.**
- Exteriors only. Don't learn layering from AldermereCenter (Ryan: it's messed up); tile *compositions* there are fine.
- Nothing that blocks movement right at a map edge unless it continues on the neighbouring map (`neighbors=N` renders).
  A tree/bush half off the edge, or cliffs ending at the edge, are fine when the neighbouring map blocks the matching
  spot on its side (Ryan checks this with the editor's adjacent-map edges, 2026-12-05): check the neighbour and say so.
- Only 3-5 kinds of trees/bushes per map; re-use the kinds already on it.
- **Single doors on ordinary houses.** Double doors only on big or public buildings (12+ wide, like the inn).
- **No signs** (shop signs, building markers): Ryan places those; strip them from anything copied. Don't make a
  second copy of one of his distinctive buildings: change it (narrower wings, no awning, other roof) so it reads as new.
- While Claude Control is on, every map can be edited with no prompt (Ryan, 2026-12-11: turning control on is the
  permission). Editors older than that build still ask once per map; if one says no, stop and ask, never retry around it.
- **Linking maps:** `EC map.properties map=<Map> east=<Other>` sets a neighbour and links it back (reciprocal by
  default; `reciprocal=false` for one side only; clear with `east=`). It never saves. Only link maps Ryan asked to
  link, and report any `replaced` link. Needs an editor built on or after 2026-12-11.
- **Objects:** `object.add` / `object.update` place and change layer changers, transporter pairs (`type=transporter ... destination=<Map>`)
  and scene triggers of any size (`width`/`height`); see docs/claude-control.md. Editor built on or after 2026-12-12.
- **Exporting:** `map.export` / `scene.export` only when Ryan's task calls for it; they write the game files, never save.
- Exit code 3 = no connection. The editor answers one client at a time, so while other agents work it may only be
  busy: `mapio.ec` retries for a minute; when calling EditorClient directly, try again a few times. Still 3: control is off, ask Ryan to turn on **Tools > Claude Control > Allow** (it's off after every restart).
  `busy` = he has a dialog open; wait and retry.

## Ask Claude button (main session only, not map agents)
Starting, handling and stopping the listener for Ryan's **Ask Claude** button is the **listen** skill (`/listen`,
`/listen off`). A press means "see tags" on that map; the script it runs is `scripts/wait_look.py` here.

## Talking about places
- **User Tags** ("tags" when Ryan says it): `EC userTag.list map=<Map>` -> name, colour, rectangle, description. The
  description is his instruction for that area. **Read every tag on the map before starting any work, in the order
  the list gives (the order he created them; editing a tag keeps its place)**: later tags can add context to earlier
  ones ("the house in Tag 1" ... "its path goes here"), so plan from all of them together, not one at a time. When
  handing a task to an agent, pass all the tags in that order. A tag marks **where and roughly how big**, not an exact outline:
  "add a house to (tag)" doesn't mean fill the rectangle. Vary the shape (L-shapes, wings, cross-gables, offsets,
  smaller than the tag) so buildings aren't all rectangles; stay mostly inside the tag.
  A tag whose name or description says "leave" (e.g. "Leave", "Leave alone") protects everything in it: don't
  change anything inside it, even when a broad request ("make the houses more interesting") would reach it. He may name a tag by colour ("the red tag"): match on `color`; if
  two tags share it, ask which (list their names and positions). They persist in `<Map>.tags.json`. His Select-tool selection:
  `EC map.selection`.
- **Claude Tags** ("tags" when I say it; never say "highlights"): `EC claudeTag.show map=<Map> areas='[{"x":..,"y":..,"width":..,"height":..}]' label="..." color=cyan` (`reveal=true` only when asked to move his view); `claudeTag.clear`.
- **Point, don't describe:** any question or report about specific spots puts labelled Claude Tags on them
  (label starts with the question number) and refers to the tags; coordinates alone confuse Ryan. Labels are at most 40 characters.
- Don't guess an ambiguous instruction when getting it wrong means a big redo: check the live map, then ask one
  numbered question with a recommendation and a short sketch of the options.

## The loop
0. **Tilesets first.** `python scripts/tilesets.py` compares every tileset with the saved snapshot. Added tiles:
   render the tileset, look at them, ask Ryan what they're for (or say what they look like), add them to
   `data/tiles.json` with a `use` line, then `python scripts/tilesets.py snapshot`. Changed or removed tiles: stop and
   check which names in `data/tiles.json` (and the rules doc) they break before placing anything.
1. **Look.** `EC map.describe map=<Map>` (layers, neighbours), `userTag.list`, and a render:
   `EC render.map map=<Map> x= y= width= height= scale=0.75 grid=true coords=true tags=true out=<png>` then view the
   PNG with Read. Render neighbours (`neighbors=3`) near map edges. Renders go to
   `C:\Users\Ryan\AppData\Local\Temp\KE.Editor\ClaudeRenders\`.
2. **Read the live tiles** for the work area (`mapio.read`), never an old copy: Ryan edits between turns.
   Learn from his existing work first (dump a building/patch he made with `mapio.show`) when using new tiles.
   `EC render.tileset tileset=<Name> out=<png>` shows a tileset with logical indices.
3. **Plan in a script** in the scratchpad: copy the state (`mapio.clone`), change the copy with the helpers below,
   check it (cliff checks, overlaps with existing trees/bushes, rules doc). Before planning, `mapio.ryan_edits(map,
   state)` lists cells he changed since my last write: look at them (render) and work around them.
4. **Send it** with `mapio.safe_batch(map, before, after)` (one atomic batch, hundreds of ops are fine). Never
   `run_batch(diff_ops(...))` directly.
5. **Render and look.** Fix what looks wrong with a small follow-up batch built the same way (diff from a fresh read).
6. **Report** in plain language: what was built, what was removed and why, any call I made where his intent was
   unclear, what he must do (collision, saving), and numbered questions with a recommendation each.

## Tile names (`data/tiles.json`)
Scripts use tile *names* from the catalogue (`catalogue.tile("building.door.top")`), not bare numbers, so a new or
changed tile is one edit there. Each entry has a `use` line saying when to use it. Cliff ids are still in
`cliffs.py` / the rules doc table. Double doors: `buildings.double_door()` (uses the mirrored left leaf once it
exists; also swap it into the inn-style template's left leaf).

## Scripts (`scripts/`, standard library only)
```python
import sys; sys.path.insert(0, r"C:\Users\Ryan\.claude\skills\map-building\scripts")
import mapio, cliffs, paths, buildings, layershift
st = mapio.read("AldermereNorth", 0, 0, 34, 42)          # {layer: {(x,y): ["Tileset:n", ...]}}
# read tiles carry their look: "Tileset:n[@dx,dy][@vN]" (nudge, variant); diff_ops repaints them the same way.
# A plain "Tileset:n" (what the builders make) paints as the Brush does. mapio.base(t) strips the suffixes,
# mapio.parse(t) -> (tileset, n, dx, dy, variant). Compare read tiles with base() when matching by tile id.
plan = mapio.clone(st)
```
- `cliffs.autotile(P)` / `cliffs.level(P, above=[...])`: a level's cell set -> `up` (edges, on the level's layer) and
  `lo` (faces, on the layer below); `cliffs.to_tiles()` makes tile strings. Checks: `cliffs.corner_over_face(up, lo)`
  (must be empty), `cliffs.straight_runs(up, lo)` (runs over 4) and `cliffs.tight_curves(lo)` (two curves back to back;
  must be empty). `cliffs.mask(rows, x0, y0)` turns ASCII into cells.
  Autotile the whole level including its existing part near the edit, then paint only the cells in your window.
- `cliffs.bank_joins(plan[layer])`: water-bank pieces that don't meet their neighbour; must be empty after any bank work.
- `paths.tiles(Q, virtual)`: worn cobblestone (Background). Put the door's wall-row cells and the road column where a
  path joins in `virtual` so the path runs right up to them. Where a path meets the road use `paths.road_junction(Q, border_x, rows)`
  (Ryan's way: the road border stays, the path piece goes under it; wear rocks are random, usually none).
  For a road's or plaza's *top/bottom* border (no rocks known there yet), do the same by hand: put the border cells
  and the road cells just past them in the set used for choosing pieces, then each border cell = [path piece] + its
  own Cobblestone border tiles (AldermereCenter house paths, 2026-12-04).
  `paths.lane(x0, x1, top, height)` and `paths.rect(...)` build Q; keep Q at least 2 wide.
  `assert not paths.double_corners(Q)` too (a 2-high diagonal lane leaves square notches; include the virtual cells).
  `assert not paths.misaligned(Q)` before sending (a printed warning got missed once): a band that shifts a row needs a transition column where both rows are path.
  Every door a path reaches goes in `virtual` (its cell and the ones either side), also when re-picking pieces later.
- `buildings.stone_house(...)` / `buildings.timber_house(...)` -> (layers dict, door cell); `buildings.stack_onto(plan, parts)`.
  **Varied shapes from sections:** place two or three box sections side by side with different depths and roof
  heights so one projects and another is recessed (L-shapes, projecting centre, low side wing), mixing stone and
  timber; keep the door on a projecting section; roofs simply meet edge to edge. See AldermereCenter's houses
  (2026-12-04): projecting stone front + recessed wing, timber house + low stone wing, centre with two lower wings.
  **Tall-gable house** (Ryan: "fantastic"): `buildings.tall_gable_house(x0, y0, left, right, kind="red"|"teal",
  wing_wins, chimney)` -> his 5-wide tall front gable (plaster triangle, window, door in the middle) with stone wings
  either side (0 = no wing on that side; the joins pick the matching left/right pieces). First choice for a new house.
  `left_wins` / `right_wins` place each wing's windows separately. A dormer on a red wing: `DORMER3` stacked at wing
  rows y0+4 and y0+5. Vary designs across neighbouring houses (not three tall gables in a row).
  **Removing an old house:** strip only its shadow tiles (45, 43) from Background / Background-Overlay stacks, never
  whole overlay cells: Ryan keeps nudged path pieces on Background-Overlay beside doors. On multi-section houses only
  the projecting part needs a side shadow where a wing would otherwise cover it.
  **Front-gabled house** (Ryan's favourite pieces, from the inn): `buildings.gabled_house(x0, y0, left, right,
  door="single"|"double", door_col, wing_wins, dormers, chimney)` -> stone wings with a 3-row red roof and a 4-wide
  timber front gable (valleys 67/19+24+74/55+79+30+79, ridge 48+68/48+70, braced top wall 178+62+38 ... 180+64+42,
  shuttered windows 137+138) whose walls come one row forward with the door. Lean on it for red-roofed houses.
  `kind="teal"` / `"straw"` work too: `buildings.recolor(parts, kind)` maps any red roof/gable piece to that colour
  (same layout further down the tileset: teal 12 rows, straw 22 rows for the flat roof and 24 for the gable block),
  on anything, including captured templates. Dormers on a 3-row roof are red-only so far.
  **Every roof piece has a left and a right version** (`buildings.mirror_piece(t)`: gable-block columns 3<->7, 4<->6),
  e.g. Ryan's small side gable 28+50 / 28+58 on a right wing is 24+46 / 24+54 on a left one. Use the matching side.
  Bigger buildings come from **Ryan's own**: `buildings.capture(state, x, y, w, h, layer_order, keep=...)` merges a
  building's layers into one template (ground and ground shadows dropped), then `buildings.place(tpl, x0, y0,
  fg_rows, walk_rows, ground_rows, cols=[...], rows=[...])` lays it out with today's layering and fresh shadows;
  pick/repeat `cols`/`rows` to narrow or widen wings (watch for half windows: 73 above must keep its 78 below).
  `buildings.remove(plan, parts)` takes a building back off. **Ryan's tall-gable house** (AldermereCenter x 55-62,
  rows 23-32, his own design): a 5-wide front gable whose roof rises above a timber side wing, triangle filled with
  plaster 112 under the gable pieces, chimney 36. Capture it (`capture(state, 55, 23, 8, 10, ["Layer 1","Foreground"])`)
  and place it with fg_rows=range(0,7), walk_rows=range(7,10) to reuse it, varying the wing (cols) so it isn't a copy.
  `buildings.mirror_building(parts, x0, W)` flips any building left to right (other-side roof pieces, swapped wall
  ends): Ryan's tall-gable house flipped puts its wing on the right and uses 34+82+83 at the corner.
  **The roof block as drawn** (lay frame rows 0-11, columns 3-7 out on the map to see it): rows 0-5 the big A-frame;
  rows 6-8 the **cross block** (raised top 40 above, a front ridge 47/48/49 55/56/57 with small side gables 46/54 and
  50/58, braces 62/63/64 under it over a timber gable wall); rows 9-11 eave slopes 67/74/79 and 71/76/83 with small
  triangles 80/82 (they hang past a big front gable onto a lower wing, not hip ends) and a stand-alone dormer
  69/75/81. Worked example of a mirrored copy: `scripts/example_cross_and_mirror.py`. **Ryan didn't like the cross block
  used whole as a front section** (raised stub, cramped side gables); between wings use his tall front gable instead,
  with the wing joins mirrored on the right side (67 / 24+74 / 30+80+79 on the left; 71 / 28+76 / 34+82+83 on the right).
  Other sources so far: the Academy (cross-gable stone house,
  AldermereAcademy x 30-40 rows 20-30) and the inn (timber with centre gable, double door and porch steps,
  AldermereCenter x 48-59 rows 1-10; leave out its Castle step tiles (row 9): on a worn path the path itself runs to
  the double door). Opaque tiles (steps) make the editor drop whatever is under them.
- `layershift.shift_up(plan, cells)`: when a region becomes higher ground, everything on Layer 1-3 there moves up one.
  `layershift.shift_one(plan, cells, "Layer 2", "Layer 3")` moves just one layer (raising a spot inside a plateau).
- `mapio.render(...)`, `mapio.show(plan, layer, x0, x1, y0, y1)` for checking by eye.

## Re-layering an older map (AldermereCenter, 2026-12-04)
To bring a map to Ryan's layer set-up (Background = ground only; Layer 1 = walk; Layer 2 = cliff tops; Foreground =
roofs, upper walls, canopies, awnings): **rename layers so the walk layer keeps its collision shapes** (collision
belongs to a layer and I never touch it), then move tiles between layers by kind in one batch (renames first, then
the tile diff). Sort *every* tile by kind, including the ones on a layer that looks like ground (Center's "Merchant" layer held the
fountain): only grass, road/path pieces, small rocks, ground shadows and ground steps stay on Background. Then list
what is left on Background that isn't ground and check it. Send it with `mapio.safe_batch(map, before, after,
pre=[layer ops], live_names={new name: today's name, added layer: None})`: renames/adds/moves first, the tile diff
after, one atomic batch, with the ledger and last-moment checks. Render the whole map before and after (same layers,
same scale 1, no grid/tags/collision) and **compare the two PNGs byte for byte (pixel by pixel)**: any difference means
variants or nudges were lost (AldermereAcademy 2026-12-09: before mapio kept `@vN`, a split re-rolled 3577 grass cells).
Also check the moved draw order per cell: a tile that drew over another must still do so. Worked example:
`scripts/example_layer_split.py`.

## After the work
- New tile knowledge Ryan approved -> `MAP_AUTHORING_RULES.md`. New reusable code -> `scripts/` here (keep it tested
  against the live map read-only: rebuild a known patch and compare, scripts/verify.py).
- After changing mapio: `python scripts/roundtrip.py --live` (variants and nudges survive a clone/diff/repaint).
- Verify after changing the scripts: `python scripts/verify.py` rebuilds AldermereNorth's lanes and the five houses at
  x 40-69 rows 30-53 (`buildings`), and compare with the live tiles; expect zero mismatches.
