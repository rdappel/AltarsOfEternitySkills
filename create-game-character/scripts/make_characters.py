"""Makes in-game characters from the D:\\AoE art and the wiki. See ../SKILL.md.

  python make_characters.py                          report only, writes nothing
  python make_characters.py --apply [folder...]      makes the new characters that have a good sheet
  python make_characters.py --update-sheets [folder...]   swaps the sheet of characters already in the game

Folders are the art folders' names (AldenHarker). Standard library only.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import png

GAMES = Path(r"C:\Users\Ryan\Desktop\Game Projects")
PROJECT = GAMES / "RPG" / "AltarsOfEternity"
CONTENT = GAMES / "RPG" / "AltarsGame" / "AltarsGame" / "Content"
WIKI = GAMES / "AltarsOfEternityWiki" / "src" / "content" / "characters"
ART = Path(r"D:\AoE")
BACKUPS = Path(r"D:\AltarsWorktrees\scratch")
TEMPLATE = Path(__file__).resolve().parent.parent / "template.json"
PROJECT_FILE = "AltarsOfEternity.keproject"
NEW_FOLDER = "Non-Playable"
CONTENT_FROM_PROJECT = r"..\AltarsGame\AltarsGame\Content"

SHEET_SIZE = 512
FRAME = 64
OVERWORLD, DIALOG = 0, 2            # component kinds
TITLES = ("Captain ",)              # in a wiki name, but not part of the in-game Name


def actor_id(name):
    """The editor's CharacterActorId rule: "Maelis Hale-Arden" -> maelis_hale_arden."""
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def dialog_id(name):
    """Ryan's dialog ids are the name with dashes: "Maelis Hale-Arden" -> maelis-hale-arden."""
    return actor_id(name).replace("_", "-")


def to_json(value):
    """JSON as the editor's serializer writes it (2 spaces, CRLF, its escapes), so a file keeps its other lines."""
    text = json.dumps(value, indent=2, ensure_ascii=False)
    text = text.replace('\\"', "\\u0022")
    text = re.sub(r"[^\x20-\x7e\n]|['<>&+`]", lambda m: "".join(
        f"\\u{unit:04X}" for unit in _utf16(m.group(0))), text)
    return text.replace("\n", "\r\n")


def _utf16(text):
    data = text.encode("utf-16-be")
    return [int.from_bytes(data[i:i + 2], "big") for i in range(0, len(data), 2)]


def read_text(path):
    return Path(path).read_bytes().decode("utf-8-sig")


def write_text(path, text):
    """Through a temporary file, so a failure never leaves half a file."""
    temporary = Path(f"{path}.tmp")
    temporary.write_bytes(text.encode("utf-8"))
    os.replace(temporary, path)


def read_wiki():
    """{folder: {name, display, page}} for every wiki character."""
    found = {}
    for page in sorted(WIKI.rglob("*.mdx")):
        text = read_text(page)
        full = re.search(r"^name:\s*(.+?)\s*$", text, re.M).group(1).strip("\"'")
        nickname = re.search(r"\(\W*([\w' -]+?)\W*\)", full)
        name = re.sub(r"\s*\(.*\)", "", full)
        for title in TITLES:
            name = name.removeprefix(title)
        speaker = re.search(r"- label:\s*In-game speaker name\s*\n\s+value:\s*(.+?)\s*$", text, re.M)
        display = speaker.group(1).strip("\"'") if speaker else nickname.group(1) if nickname else name.split()[0]
        found[name.replace(" ", "")] = {"name": name, "display": display, "page": page}
    return found


def read_game(project):
    """{actor id: {path, data, text}} for every .kecharacter in the Characters folder."""
    found = {}
    for path in sorted((project / "Characters").rglob("*.kecharacter")):
        text = read_text(path)
        data = json.loads(text)
        found[actor_id(data["name"])] = {"path": path, "data": data, "text": text}
    return found


def sheets_used(data):
    return {data["sourceImage"]} | {s["sourceImage"] for s in data.get("animationSets", []) if s.get("sourceImage")}


def sheet_problem(image):
    """Why a sheet can't use the template's animations, or None."""
    width, height, dots = image
    if (width, height) != (SHEET_SIZE, SHEET_SIZE):
        return f"the sheet is {width}x{height}, not {SHEET_SIZE}x{SHEET_SIZE}"
    across = SHEET_SIZE // FRAME
    empty = [cell for cell in range(across * across) if not any(
        dots[(cell // across * FRAME + y) * width + cell % across * FRAME + x][3]
        for y in range(FRAME) for x in range(FRAME))]
    return f"empty frames: {empty}" if empty else None


def same_bytes(a, b):
    return a.stat().st_size == b.stat().st_size and a.read_bytes() == b.read_bytes()


def survey(project, content):
    """What every art folder needs: a list of dicts with folder, state, problems and what was found."""
    wiki, game = read_wiki(), read_game(project)
    sheet_root, head_root = ART / "Spritesheets", ART / "Characters"
    folders = sorted({p.name for root in (sheet_root, head_root) for p in root.iterdir() if p.is_dir()})
    images, entries = {}, []
    for folder in folders:
        sheet, heads = sheet_root / folder / "Default.png", sorted((head_root / folder).glob("*.png"))
        entry = {"folder": folder, "sheet": sheet, "heads": heads, "wiki": wiki.get(folder), "problems": []}
        entries.append(entry)
        name = entry["wiki"]["name"] if entry["wiki"] else folder
        entry["game"] = game.get(actor_id(name))
        if not entry["wiki"]:
            entry["problems"].append("no wiki page has this folder's name")
        if not any(h.name == "Default.png" for h in heads):
            entry["problems"].append("no Default.png headshot")
        entry["portraits"] = [h for h in heads if not (content / "Images" / "Characters" / folder / h.name).exists()
                              or not same_bytes(h, content / "Images" / "Characters" / folder / h.name)]
        if not sheet.exists():
            others = [p.name for p in (sheet_root / folder).glob("*.png")] if (sheet_root / folder).is_dir() else []
            entry["state"] = "waiting"
            if others:
                entry["problems"].append(f"the sheet is named {', '.join(others)}, not Default.png")
            continue
        image = images[folder] = png.pixels(sheet)
        if problem := sheet_problem(image):
            entry["problems"].append(problem)
        if not entry["game"]:
            entry["state"] = "new"
            continue
        data, path = entry["game"]["data"], entry["game"]["path"]
        current = path.parent / data["sourceImage"]
        entry["current"] = current
        entry["shared"] = [g["data"]["name"] for g in game.values() if g is not entry["game"]
                           and g["path"].parent == path.parent and data["sourceImage"] in sheets_used(g["data"])]
        before = png.pixels(current) if current.exists() else (0, 0, [])
        entry["own_layout"] = before[:2] == image[:2] and not entry["shared"]
        entry["changed"] = (sum(a != b for a, b in zip(before[2], image[2]))
                            if before[:2] == image[:2] else "a different size")
        entry["state"] = "update" if entry["changed"] else "same"
    for folder, image in images.items():
        twins = [other for other, them in images.items() if other != folder and them == image]
        if twins:
            next(e for e in entries if e["folder"] == folder)["problems"].append(
                f"the same sheet as {', '.join(twins)}")
    return entries


def new_character(entry, template):
    name, folder = entry["wiki"]["name"], entry["folder"]
    sheet, dialog = f"{folder}.png", dialog_id(name)
    portraits = rf"{CONTENT_FROM_PROJECT}\Images\Characters\{folder}"
    named = [{"name": head.stem.lower(), "portraitPath": rf"{portraits}\{head.name}"}
             for head in entry["heads"] if head.name != "Default.png"]
    speech = {"kind": DIALOG, "isPending": False, "animationSetId": "", "dialogId": dialog,
              "portraitPath": rf"{portraits}\Default.png", "moveSpeed": 1, "priceMultiplier": 1}
    if named:
        speech["namedPortraits"] = named
    speech["displayName"] = entry["wiki"]["display"]
    return {
        "name": name, "sourceImage": sheet,
        "frameWidth": template["frameWidth"], "frameHeight": template["frameHeight"],
        "defaultAnimation": template["defaultAnimation"], "animationGroups": template["animationGroups"],
        "collisionCircle": template["collisionCircle"],
        "binaryExportFilePath": rf"{CONTENT_FROM_PROJECT}\Characters\{folder}.kecharbin",
        "dialogId": dialog, "portraitPath": rf"{portraits}\Default.png",
        "animationSets": [{"id": "base", "sourceImage": sheet, "animationGroups": template["animationGroups"]}],
        "components": [template["overworld"], speech],
    }


def add_to_project(text, stored_paths):
    """The project file's text with the paths added after its last character; nothing else changes."""
    block = re.search(r'"characterPaths": \[(.*?)\r\n  \]', text, re.S)
    lines = "".join(f",\r\n    {json.dumps(path)}" for path in stored_paths)
    added = text[:block.end(1)] + lines + text[block.end(1):]
    before, after = json.loads(text), json.loads(added)
    if after["characterPaths"] != before["characterPaths"] + stored_paths or \
            {**after, "characterPaths": 0} != {**before, "characterPaths": 0}:
        raise RuntimeError("the project file isn't laid out as expected; nothing was written to it")
    return added


def editor_is_open():
    listed = subprocess.run(["tasklist", "/FI", "IMAGENAME eq KE.Editor.UI.exe"], capture_output=True, text=True)
    return "KE.Editor.UI.exe" in listed.stdout


def back_up(path, base, backup):
    if path.exists():
        target = backup / path.relative_to(base)
        if target.exists():
            raise RuntimeError(f"a backup is already there: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def copy_portraits(entry, content, backup):
    for head in entry["portraits"]:
        target = content / "Images" / "Characters" / entry["folder"] / head.name
        if target.exists() and target.stat().st_mtime > head.stat().st_mtime:
            print(f"  kept the game's newer portrait {entry['folder']}/{head.name}")
            continue
        back_up(target, content, backup / "Content")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(head, target)
        print(f"  copied portrait {entry['folder']}/{head.name}")


def make_new(entries, project, content, backup, template):
    folder = project / "Characters" / NEW_FOLDER
    for entry in entries:
        for target in (folder / f"{entry['wiki']['name']}.kecharacter", folder / f"{entry['folder']}.png"):
            if target.exists():
                raise RuntimeError(f"already there, nothing was made: {target}")
    stored = [rf"Characters\{NEW_FOLDER}\{entry['wiki']['name']}.kecharacter" for entry in entries]
    project_file = project / PROJECT_FILE
    project_text = add_to_project(read_text(project_file), stored)
    back_up(project_file, project, backup)
    for entry in entries:
        name = entry["wiki"]["name"]
        shutil.copy2(entry["sheet"], folder / f"{entry['folder']}.png")
        write_text(folder / f"{name}.kecharacter", to_json(new_character(entry, template)))
        print(f"made {name} (shown as {entry['wiki']['display']})")
        copy_portraits(entry, content, backup)
    write_text(project_file, project_text)


def update_sheets(entries, project, backup, template):
    for entry in entries:
        path, data, text = (entry["game"][k] for k in ("path", "data", "text"))
        if entry["own_layout"]:
            back_up(entry["current"], project, backup)
            shutil.copy2(entry["sheet"], entry["current"])
            print(f"replaced {data['name']}'s {entry['current'].name}")
            continue
        sheet = path.parent / f"{entry['folder']}.png"
        base = [s for s in data["animationSets"] if s["id"] == "base"]
        if sheet.exists() or len(base) != 1 or to_json(data) != text:
            raise RuntimeError(f"can't give {data['name']} its own sheet safely; change it in the editor")
        back_up(path, project, backup)
        shutil.copy2(entry["sheet"], sheet)
        for part in (data, base[0]):
            part["sourceImage"], part["animationGroups"] = sheet.name, template["animationGroups"]
        data["defaultAnimation"] = template["defaultAnimation"]
        write_text(path, to_json(data))
        print(f"gave {data['name']} its own {sheet.name} and the standard animations")


def report(entries):
    def show(title, state, line):
        chosen = [e for e in entries if e["state"] == state]
        print(f"\n{title} ({len(chosen)})")
        for entry in chosen:
            print(f"  {entry['folder']}: {line(entry)}")
    show("New, with a sheet", "new", lambda e: f"{e['wiki']['name']}, shown as {e['wiki']['display']}" if e["wiki"] else "?")
    show("In the game with a different sheet", "update", lambda e: (
        f"{e['changed']} pixels differ" if isinstance(e["changed"], int) else "has a placeholder sheet")
        + (f"; shares {e['current'].name} with {', '.join(e['shared'])}" if e["shared"] else ""))
    show("Waiting for a sheet", "waiting", lambda e: "in the game with a placeholder" if e["game"] else "not in the game")
    print(f"\nUp to date: {sum(e['state'] == 'same' for e in entries)}")
    stale = [f"{e['folder']}/{h.name}" for e in entries for h in e["portraits"]]
    print(f"Portraits missing from the game or different there: {', '.join(stale) or 'none'}")
    print("Problems:" if any(e["problems"] for e in entries) else "Problems: none")
    for entry in entries:
        for problem in entry["problems"]:
            print(f"  {entry['folder']}: {problem}")


def choose(entries, state, names):
    unknown = set(names) - {e["folder"] for e in entries if e["state"] == state}
    if unknown:
        raise RuntimeError(f"not in the '{state}' list: {', '.join(sorted(unknown))}")
    chosen = [e for e in entries if e["state"] == state and (not names or e["folder"] in names)]
    for entry in (e for e in chosen if e["problems"]):
        print(f"skipped {entry['folder']}: {'; '.join(entry['problems'])}")
    return [e for e in chosen if not e["problems"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", nargs="*", metavar="FOLDER")
    parser.add_argument("--update-sheets", nargs="*", metavar="FOLDER")
    parser.add_argument("--backup", type=Path, help="where replaced files are copied first")
    parser.add_argument("--project", type=Path, default=PROJECT, help="another copy of the project, to try things out")
    parser.add_argument("--content", type=Path, default=CONTENT, help="another Content folder, to try things out")
    options = parser.parse_args()

    writes = options.apply is not None or options.update_sheets is not None
    if (options.project == PROJECT) != (options.content == CONTENT):
        sys.exit("Give --project and --content together, or neither.")
    if writes and options.project == PROJECT and editor_is_open():
        sys.exit("KE.Editor is open: it would overwrite the project file. Ask Ryan to save and close it first.")

    entries = survey(options.project, options.content)
    if not writes:
        return report(entries)
    template = json.loads(read_text(TEMPLATE))
    backup = options.backup or BACKUPS / f"characters-before-{datetime.datetime.now():%Y%m%d-%H%M%S}"
    print(f"backup: {backup}")
    # Chosen before anything is written, so a wrong name changes nothing.
    new = choose(entries, "new", options.apply) if options.apply is not None else []
    old = choose(entries, "update", options.update_sheets) if options.update_sheets is not None else []
    if new:
        make_new(new, options.project, options.content, backup, template)
    if old:
        update_sheets(old, options.project, backup, template)
    print(f"{len(new)} made, {len(old)} sheets swapped")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        sys.exit(f"Stopped: {error}")
