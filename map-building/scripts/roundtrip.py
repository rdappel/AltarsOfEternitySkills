"""Check that mapio keeps variants and nudges when it moves or repaints tiles. Read-only.
Offline part: recorded map.cells output -> tile strings -> repaint ops -> the same tiles back.
Live part (Claude Control on): read cells with a variant (grass) and a nudge (crate tops, AldermereAcademy x 45-47
rows 26-27), clone, diff -> no ops; and repainting them from empty would paint the same variant and offsets."""
import sys; sys.path.insert(0, r"C:\Users\Ryan\.claude\skills\map-building\scripts")
import mapio

# map.cells format=list output as recorded from AldermereAcademy (2026-12-09)
RECORDED = [
    {"x": 22, "y": 28, "tiles": [{"tileset": "Exterior", "tile": 0, "variant": 3, "frame": 3}, {"tileset": "Exterior", "tile": 45}]},
    {"x": 21, "y": 29, "tiles": [{"tileset": "Exterior", "tile": 0, "variant": 4, "frame": 33}]},
    {"x": 46, "y": 27, "tiles": [{"tileset": "Tileset2", "tile": 860}, {"tileset": "Tileset2", "tile": 860, "offsetX": -16, "offsetY": -16}]},
    {"x": 1, "y": 1, "tiles": [{"tileset": "Exterior", "tile": 3, "variant": 2, "frame": 14, "offsetX": 4, "offsetY": -6}]},
]


def check(map_name, st):
    """0 ops for an unchanged clone; from empty, the paint args rebuild every tile string exactly."""
    assert mapio.diff_ops(map_name, st, mapio.clone(st)) == [], "unchanged clone produced ops"
    empty = {L: {} for L in st if not L.startswith("_")}
    ops = mapio.diff_ops(map_name, empty, st)
    back = {}
    for o in ops:
        a = o["args"]
        back.setdefault(a["layer"], {}).setdefault((a["x"], a["y"]), []).append(
            mapio.make(a["tileset"], a["tile"], a.get("offsetX", 0), a.get("offsetY", 0), a.get("variant")))
    want = {L: d for L, d in st.items() if not L.startswith("_") and d}
    assert back == want, "repaint lost a variant or nudge"
    n = sum(1 for o in ops if o["op"] == "tiles.paint")
    nv = sum(1 for o in ops if "variant" in o["args"]); nn = sum(1 for o in ops if "offsetX" in o["args"])
    return n, nv, nn


st = {"L": {(c["x"], c["y"]): [mapio.tile_str(t) for t in c["tiles"]] for c in RECORDED}}
assert st["L"][(22, 28)] == ["Exterior:0@v3", "Exterior:45"] and st["L"][(1, 1)] == ["Exterior:3@4,-6@v2"]
assert mapio.parse("Exterior:3@4,-6@v2") == ("Exterior", 3, 4, -6, 2) and mapio.base("Exterior:3@4,-6@v2") == "Exterior:3"
assert mapio.nudged("Exterior:0@v3", 0, 6) == "Exterior:0@0,6@v3"
assert mapio.diff_ops("X", {"L": {}}, {"L": {(0, 0): ["Exterior:0"]}})[0]["args"].get("variant") is None  # new plain tile: Brush default
print("offline: paints %d, with variant %d, with nudge %d - ok" % check("Offline", st))

if "--live" in sys.argv:
    M = "AldermereAcademy"
    live = mapio.read(M, 40, 20, 10, 10, ["Background", "Layer 2", "Foreground"])
    print("live:    paints %d, with variant %d, with nudge %d - ok" % check(M, live))
