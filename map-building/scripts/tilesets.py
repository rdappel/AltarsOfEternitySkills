"""Notice tileset changes before placing anything (Ryan adds tiles, e.g. a mirrored door).

check()    -> compare every tileset in the live project with data/tileset-snapshot.json; prints added / changed /
              removed tiles. Run at the start of every map task. Added tiles: render the tileset, look at them, and
              ask Ryan what they're for (or say what they look like); then add them to data/tiles.json and snapshot().
snapshot() -> save the live state as the new baseline (after the catalogue is updated).
"""
import json, os
import mapio

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, "..", "data", "tileset-snapshot.json")


def live():
    out = {}
    for ts in mapio.ec("project.describe")["tilesets"]:
        d = mapio.ec("tileset.describe", f"tileset={ts['name']}")
        out[ts["name"]] = {str(t["index"]): [t["frame"], t["opaque"]] for t in d["tiles"]}
    return out


def snapshot():
    json.dump(live(), open(SNAP, "w"), indent=0, sort_keys=True)


def check(verbose=True):
    if not os.path.exists(SNAP):
        return {"no_snapshot": True}
    old, new = json.load(open(SNAP)), live()
    report = {}
    for name in sorted(set(old) | set(new)):
        a, b = old.get(name), new.get(name)
        if a is None: report[name] = {"new_tileset": len(b)}; continue
        if b is None: report[name] = {"removed_tileset": True}; continue
        added = sorted((int(k) for k in set(b) - set(a)))
        removed = sorted((int(k) for k in set(a) - set(b)))
        changed = sorted(int(k) for k in set(a) & set(b) if a[k] != b[k])
        if added or removed or changed:
            report[name] = {"added": added, "removed": removed, "changed": changed}
    if verbose:
        print("tilesets unchanged" if not report else json.dumps(report, indent=1))
    return report


if __name__ == "__main__":
    import sys
    snapshot() if sys.argv[1:] == ["snapshot"] else check()
