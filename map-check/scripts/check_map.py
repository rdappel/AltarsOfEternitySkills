"""Map checks for Altars of Eternity maps (skill: map-check). Standard library only.

    python check_map.py <Map>            report only (JSON on stdout)
    python check_map.py <Map> --fix      also send the sure fixes with mapio.safe_batch (never saves)

Checks so far:
  cliff-cover  A north cliff edge (Exterior 6/7/8/13/14/15/16, and the inner corners 45/46 on that line) on an upper
               layer (Layer 2, Layer 3, ...) needs the cell under it on the same layer covered by grass (Exterior 0),
               and an inner corner (45 / 46) also the cell diagonally inward below it (down-right / down-left, when
               the cell above that one is part of the level), so a character walking on the lower layer under the
               cliff is hidden completely. Without it the feet show under the edge (Ryan, EmberfallCenter,
               2026-12-10; this rule reproduces his fix there exactly). A cell is already covered when it holds a full
               opaque piece (grass 0, side edge 11/12, face top 17-23, inner corner 48/49) on that layer or any layer
               between it and Background (AldermereNorth, 2026-12-10: grass over those hid Ryan's corner pieces).
               An empty cell, or one holding only decorations from other tilesets, is a sure fix (grass, random look,
               under the decorations); one holding another Exterior piece is unsure (reported, not changed).
"""
import json
import subprocess
import sys

sys.path.insert(0, r"C:\Users\Ryan\.claude\skills\map-building\scripts")
import mapio  # noqa: E402

EC = ["dotnet", r"C:\Users\Ryan\Desktop\Game Projects\RPG\KE.Editor\tools\EditorClient\bin\Release\net10.0\EditorClient.dll", "--compact"]
NORTH_EDGES = {6, 7, 8, 13, 14, 15, 16, 45, 46}  # north edge pieces and the inner corners on that line
LEVEL_ENDS = set(range(17, 24)) | {11, 12}  # south edge pieces and side edges: the level stops there
# Full opaque pieces: grass, side edges, face tops, the lower inner corners. One of these on the edge's layer or any
# layer between it and Background already hides a walker (Ryan, AldermereNorth, 2026-12-10).
OPAQUE = {0, 11, 12, 48, 49} | set(range(17, 24))


def describe(map_name):
    out = subprocess.run(EC + ["map.describe", f"map={map_name}"], capture_output=True, text=True, encoding="utf-8")
    return json.loads(out.stdout)["result"]


def ids(stack, tileset="Exterior"):
    return {mapio.parse(t)[1] for t in stack or [] if mapio.parse(t)[0] == tileset}


def upper_layers(names):
    def level(n):
        parts = n.split()
        return int(parts[1]) if len(parts) == 2 and parts[0] == "Layer" and parts[1].isdigit() else 0
    return [n for n in names if level(n) >= 2]


def layer_order(state):
    return [k for k in state if not k.startswith("_")]


def covered(state, L, c):
    """A full opaque piece in cell c on layer L or a layer under it (not Background)?"""
    names = layer_order(state)
    for M in names[:names.index(L) + 1]:
        if M == "Background":
            continue
        if ids(state[M].get(c)) & OPAQUE:
            return True
    return False


def cliff_cover(state, width, height):
    """-> (fixes {layer: {cell: stack}}, unsure [(layer, cell, why)])"""
    fixes, unsure = {}, []
    for L in upper_layers(layer_order(state)):
        cells = state[L]
        under = {}  # cell to cover -> the edge cell that needs it
        for (x, y), stack in cells.items():
            if ids(stack) & NORTH_EDGES:
                under.setdefault((x, y + 1), (x, y))
        for (x, y), stack in cells.items():  # an inner corner also needs the cell diagonally inward below it
            got = ids(stack)
            for corner, dx in ((45, 1), (46, -1)):
                c, above = (x + dx, y + 1), (x + dx, y)
                if corner in got and (cells.get(above) or above in under):
                    under.setdefault(c, (x, y))
        for c, edge in sorted(under.items(), key=lambda i: (i[0][1], i[0][0])):
            if not (0 <= c[0] < width and c[1] < height) or covered(state, L, c):
                continue
            stack = cells.get(c) or []
            exterior = ids(stack)
            if exterior and exterior <= {45, 46}:  # an upper inner corner with no grass under it (Ryan, 846/847)
                fixes.setdefault(L, {})[c] = ["Exterior:0"] + list(stack)
            elif any(mapio.parse(s)[0] == "Exterior" for s in stack):
                unsure.append((L, c, f"under the cliff edge at {edge[0]},{edge[1]}: holds {'+'.join(stack)}"))
            else:  # empty, or only decorations from other tilesets: grass goes under them
                fixes.setdefault(L, {})[c] = ["Exterior:0"] + list(stack)
    return fixes, unsure


def groups(cells):
    """Cells -> connected groups (8-neighbour), each as a bounding box dict."""
    left, out = set(cells), []
    while left:
        todo, g = [left.pop()], []
        while todo:
            x, y = todo.pop()
            g.append((x, y))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (x + dx, y + dy)
                    if n in left:
                        left.remove(n)
                        todo.append(n)
        xs, ys = [c[0] for c in g], [c[1] for c in g]
        out.append({"x": min(xs), "y": min(ys), "width": max(xs) - min(xs) + 1, "height": max(ys) - min(ys) + 1, "cells": len(g)})
    return sorted(out, key=lambda b: (b["y"], b["x"]))


def main():
    map_name, fix = sys.argv[1], "--fix" in sys.argv
    info = describe(map_name)
    W, H = info["width"], info["height"]
    names = [l["name"] for l in info["layers"]]
    state = mapio.read(map_name, 0, 0, W, H, names)  # every layer: covered() looks under the edge's layer
    fixes, unsure = cliff_cover(state, W, H)
    report = {"map": map_name, "cliff-cover": {
        "fix": {L: groups(c) for L, c in fixes.items()},
        "unsure": [{"layer": L, "x": c[0], "y": c[1], "why": why} for L, c, why in unsure]}}
    if fix and fixes:
        after = mapio.clone(state)
        for L, c in fixes.items():
            after[L].update(c)
        steps, protected, conflicts = mapio.safe_batch(map_name, state, after)
        report["sent"] = {"steps": steps, "protected": [list(p) for p in protected], "skipped": [list(map(str, c)) for c in conflicts]}
    print(json.dumps(report, default=str))


if __name__ == "__main__":
    main()
