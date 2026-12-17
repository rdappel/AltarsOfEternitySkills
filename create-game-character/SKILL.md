---
name: create-game-character
description: Make Altars of Eternity characters in the game (KE.Editor .kecharacter files) from Ryan's spritesheets and headshots in D:\AoE and the names in the wiki, or swap in newer sheets for characters already in the game. Use when Ryan asks to create, import or update in-game characters or their spritesheets. Not for wiki pages (that is add-character).
---

# Create in-game characters

Turns `D:\AoE\Spritesheets\<Folder>\Default.png` and `D:\AoE\Characters\<Folder>\*.png` into characters of the
AltarsOfEternity project. `<Folder>` is the wiki name without spaces (`AldenHarker`, `MaelisHale-Arden`). Run it again
whenever Ryan adds sheets: it makes only what is missing.

## What a new character gets
- **Name**: the wiki's full name without title or nickname ("Rowan Kest"). **Display Name**: the wiki's "In-game speaker
  name", else the nickname in the wiki's name ("Grav"), else the first name.
- The sheet beside it as `<Folder>.png`, in `Characters/Non-Playable/`.
- **Overworld**: the standard 20 animations, speed and collision circle (`template.json`, from Arlo Hale).
- **Dialog**: id = the name with dashes (`rowan-kest`; Ryan, 2026-12-17), the default portrait, and a named portrait per
  extra headshot. Scenes still use the actor id, `#rowan_kest`.
- **A starting dialog** with that id (step 5).
- **Nothing else.** NPCs have no stats. Battle, Merchant, affinities and the rest only when Ryan asks, and he sets them in
  the editor. Never place characters on maps as part of this.

A character with a headshot but no sheet waits for its sheet (Ryan, 2026-12-17). No placeholder bodies.

## Steps
1. **Report** (writes nothing, fine while the editor is open): `python -B scripts/make_characters.py`.
   Tell Ryan what is new, what would be swapped and any problem: a wrong file name, an empty frame, two characters with
   the same sheet, or no wiki page. A character with a problem is skipped; never work around it.
2. **Look** at each new sheet beside its headshot (hair, clothes, colours). A sheet in the wrong folder passes every
   other check.
3. **Ask Ryan to save and close KE.Editor.** It keeps the project file in memory and would overwrite it, so the script
   refuses to write while it is open. Never close it for him.
4. `... --apply [Folder...]` makes the new ones. `... --update-sheets [Folder...]` swaps the sheets of characters already in
   the game; only when Ryan asked for that. Without names, each does its whole list. Replaced files are copied to a backup
   folder first, and it prints where.
   - A character with its own 512x512 sheet gets the picture replaced under the same name.
   - One on a shared or larger placeholder gets its own `<Folder>.png` and the standard animations. Its other components
     stay as they are.
   - `--apply` also copies those characters' missing or newer portraits into the game's `Content/Images/Characters`.
5. **Starting dialogs**, with the editor still closed. Append `{id, folderPath: "", pages, variants: []}` to `dialogs` in the
   `.keproject` for each new character (back it up first; load it with `json` and write it with the script's `to_json`,
   which gives the editor's exact layout). Two short pages in the voice of the wiki's Personality and Sample Dialogue,
   like Ryan's own lines. Colour tags as he uses them (`<character>`, `<faction>`). Don't invent canon or give away a
   secret the wiki says others don't know. Show Ryan the lines. Don't write `Content/Dialogs` files: Export All would then
   skip them as changed outside the editor.
6. **Check and export** with `KE.Editor/tools/ExportCompare` (build it in Release):
   `ExportCompare export <project.keproject> <scratch folder>` must fail nothing. Run it before step 4 too, and
   `ExportCompare compare <before> <after>` must show only the characters you meant to change.
7. Copy only those characters' `.kecharbin` files to `AltarsGame/AltarsGame/Content/Characters/`, under the file name in each
   one's `binaryExportFilePath` (`AldenHarker.kecharbin`; ExportCompare names them "Alden Harker.kecharbin").
8. Report. Leave the content uncommitted: Ryan commits it. He runs File > Export > Export All for the dialogs.

To try something out, copy the project and give `--project <copy> --content <a Content copy> --backup <folder>`.

## When the sheets change shape
The script expects 512x512 sheets: 8x8 frames of 64 px, with rows 0-3 idle, push and pull (down, up, right, left) and
rows 4-7 walk and run. Another layout needs its own animations: ask Ryan.
