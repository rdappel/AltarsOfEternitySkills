# Altars of Eternity Skills

The Claude skills for Altars of Eternity, kept in one place. A skill is a folder with a `SKILL.md` that tells Claude
how to do one kind of task, plus any scripts and data it needs.

## Skills

| Skill | What it does | Works on |
| --- | --- | --- |
| [map-building](map-building/SKILL.md) | Builds and edits maps in the running editor: cliffs, paths, buildings, trees, tags | KE.Editor |
| [map-check](map-check/SKILL.md) | Checks a map for known tile mistakes, fixes the sure ones and tags them | KE.Editor |
| [listen](listen/SKILL.md) | Turns the listener for the editor's Ask Claude button on or off | KE.Editor |
| [portrait-forge](portrait-forge/SKILL.md) | Crops, resizes and files character portraits | portrait-forge CLI |
| [create-game-character](create-game-character/SKILL.md) | Makes in-game characters from the spritesheets, headshots and wiki names | AltarsOfEternity |
| [add-character](add-character/SKILL.md) | Adds a character to the wiki | Wiki |
| [update-character](update-character/SKILL.md) | Changes a character's wiki details | Wiki |
| [rename-character](rename-character/SKILL.md) | Renames a character and fixes the references to them | Wiki |

`map-check` and `listen` use scripts from `map-building`, so link all three together.

## Setup

Claude Code loads personal skills from `%USERPROFILE%\.claude\skills`. Link each skill you want from there to this
repo, so there is only one copy to edit. In PowerShell, from the root of this repo:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
'map-building', 'map-check', 'listen', 'portrait-forge', 'create-game-character',
'add-character', 'update-character', 'rename-character' | ForEach-Object {
    New-Item -ItemType Junction -Path "$HOME\.claude\skills\$_" -Target "$PWD\$_"
}
```

To unlink a skill without deleting it from the repo:

```powershell
cmd /c rmdir "$HOME\.claude\skills\map-check"
```

If you move this repo, unlink the skills and link them again.

### Requirements

- **Map skills:** Python 3 (standard library only), the .NET runtime, a Release build of KE.Editor's
  `tools/EditorClient`, and the editor running with **Tools > Claude Control > Allow** on.
- **portrait-forge:** the `portrait-forge` CLI.
- **Wiki skills:** write access to the wiki repo.

The map scripts contain absolute paths to KE.Editor and to `.claude\skills`, so they need editing on another machine.

## Adding or changing a skill

1. Edit the skill here, or add a folder named after it with a `SKILL.md`. The file starts with:

   ```yaml
   ---
   name: my-skill
   description: What it does, and when Claude should use it.
   ---
   ```

   Claude picks skills by their description, so say when to use it.
2. Link a new skill as in [Setup](#setup).
3. Add it to the table above.

Never put keys, tokens or passwords in a skill.

## Not in git

`map-building/data/ledger/` records which map cells Claude last wrote, so it can tell them apart from hand edits. It is
local to each machine. Don't run `git clean -x` here: it would delete those records.
