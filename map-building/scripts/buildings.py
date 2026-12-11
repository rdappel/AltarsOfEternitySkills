"""Houses from Buildings_Exterior_001, composed the way Ryan builds them (rules doc section 7).

Each builder returns {layer: {(x,y): [tiles...]}} to stack on top of what's there, plus the door cell.
Roof + upper wall rows -> Foreground; bottom wall rows -> the walk layer (`walk`); shadows -> Background (stacked).
"""
import catalogue as cat
B = "Buildings_Exterior_001"
ROOF = {k: tuple(tuple(r) for r in cat.ids(f"building.roof.{k}", "rows")) for k in ("red", "teal")}
_n = lambda name: int(cat.tile(name).split(":")[1])
DOOR_TOP, DOOR_BOTTOM = _n("building.door.top"), _n("building.door.bottom")
WALL, FOUND = cat.ids("building.stone.wall", "lmr"), cat.ids("building.stone.foundation", "lmr")
WIN_SMALL = _n("building.stone.window.small")
WIN_TALL = [int(t.split(":")[1]) for t in cat.entry("building.stone.window.tall")["tiles"]]
DORMER = [int(t.split(":")[1]) for t in cat.entry("building.dormer")["tiles"]]
CHIMNEY = _n("building.chimney")
TIMBER = [tuple(r) for r in cat.ids("building.timber.rows", "rows")]
WIN_TIMBER = _n("building.timber.window")
SH_BELOW, SH_RIGHT = _n("building.shadow.below"), _n("building.shadow.right")
# Ryan (2026-12-04): side shadows go on the Background overlay, nudged 6 px down so they meet the front shadow.
SIDE_SHADOW_LAYER, SIDE_SHADOW_NUDGE = "Background-Overlay", "@0,6"


def _add(out, L, x, y, t):
    out.setdefault(L, {}).setdefault((x, y), []).append(f"{B}:{t}")


def _roof(out, kind, x0, y0, W, rows):
    pattern = [0] + [1] * (rows - 2) + [2]
    for j, i in enumerate(pattern):
        r = ROOF[kind][i]
        for dx in range(W):
            _add(out, "Foreground", x0 + dx, y0 + j, r[0] if dx == 0 else r[2] if dx == W - 1 else r[1])


def _shadow(out, x0, y_top, W, H):
    for dx in range(W): _add(out, "Background", x0 + dx, y_top + H, SH_BELOW)
    for r in range(H): _side(out, x0 + W, y_top + r)


def _side(out, x, y):
    out.setdefault(SIDE_SHADOW_LAYER, {}).setdefault((x, y), []).append(f"{B}:{SH_RIGHT}{SIDE_SHADOW_NUDGE}")


def stone_house(x0, y0, W, kind="red", door=None, wins=(), dormers=(), chimney=None, roof_rows=4, walk="Layer 1"):
    """Stone walls 3 rows under a roof_rows roof. door/wins/dormers/chimney are column offsets."""
    out = {}
    _roof(out, kind, x0, y0, W, roof_rows)
    for dx in dormers:
        for j, t in zip(range(roof_rows - 3, roof_rows), DORMER): _add(out, "Foreground", x0 + dx, y0 + j, t)
    if chimney is not None: _add(out, "Foreground", x0 + chimney, y0, CHIMNEY)
    w = y0 + roof_rows
    for dx in range(W):
        e = WALL[0] if dx == 0 else WALL[2] if dx == W - 1 else WALL[1]
        f = FOUND[0] if dx == 0 else FOUND[2] if dx == W - 1 else FOUND[1]
        _add(out, "Foreground", x0 + dx, w, e)
        if dx in wins: _add(out, "Foreground", x0 + dx, w, WIN_SMALL)
        if dx == door:
            _add(out, walk, x0 + dx, w + 1, DOOR_TOP); _add(out, walk, x0 + dx, w + 2, DOOR_BOTTOM)
        else:
            _add(out, walk, x0 + dx, w + 1, e); _add(out, walk, x0 + dx, w + 2, f)
            if dx in wins: _add(out, walk, x0 + dx, w + 1, WIN_TALL[0]); _add(out, walk, x0 + dx, w + 2, WIN_TALL[1])
    _shadow(out, x0, w, W, 3)
    return out, (x0 + door, w + 2) if door is not None else None


def timber_house(x0, y0, W, kind="red", door=None, wins=(), posts=(), chimney=None, walk="Layer 1"):
    """Timber-framed walls 4 rows + stone foundation under a 3-row roof."""
    out = {}
    _roof(out, kind, x0, y0, W, 3)
    if chimney is not None: _add(out, "Foreground", x0 + chimney, y0, CHIMNEY)
    w = y0 + 3
    pat = TIMBER
    for r, (l, m, rr, post) in enumerate(pat):
        L = "Foreground" if r < 2 else walk
        for dx in range(W):
            t = l if dx == 0 else rr if dx == W - 1 else post if dx in posts else m
            if dx == door and r == 3: t = DOOR_TOP
            _add(out, L, x0 + dx, w + r, t)
            if r in (0, 2) and dx in wins and t == m: _add(out, L, x0 + dx, w + r, WIN_TIMBER)
    for dx in range(W):
        _add(out, walk, x0 + dx, w + 4, DOOR_BOTTOM if dx == door else FOUND[0] if dx == 0 else FOUND[2] if dx == W - 1 else FOUND[1])
    _shadow(out, x0, w, W, 5)
    return out, (x0 + door, w + 4) if door is not None else None


def stack_onto(state, parts):
    """Stack a builder's output onto a State (in place)."""
    for L, cells in parts.items():
        for k, v in cells.items():
            state.setdefault(L, {}).setdefault(k, [])
            state[L][k] = state[L][k] + v


# ---- Templates: copy one of Ryan's buildings and place it elsewhere with today's layering -----------------------------
GROUND = ("Exterior:0", "Cobblestone:")      # ground under a building: not part of it
SHADOW = (f"{B}:{SH_BELOW}", f"{B}:{SH_RIGHT}", f"{B}:{SH_RIGHT}{SIDE_SHADOW_NUDGE}")


def capture(state, x, y, w, h, layer_order, keep=lambda t, x, y: True):
    """Merge the given layers (bottom first) into one stack per cell, relative to (x, y), without the ground and
    without shadows lying on ground (place() draws its own). keep(tile, dx, dy) can drop decoration you don't want."""
    tpl = {}
    for L in layer_order:
        for (cx, cy), stack in state.get(L, {}).items():
            if not (x <= cx < x + w and y <= cy < y + h): continue
            tpl.setdefault((cx - x, cy - y), []).extend(stack)
    out = {}
    for k, stack in tpl.items():
        on_ground = bool(stack) and stack[0].startswith(GROUND)
        s = [t for t in stack if not t.startswith(GROUND) and not (on_ground and t in SHADOW) and keep(t, *k)]
        if s: out[k] = s
    return out


def place(tpl, x0, y0, fg_rows, walk_rows, ground_rows=(), cols=None, rows=None, walk="Layer 1", shadows=True):
    """Lay a captured template out at (x0, y0). cols/rows: which template columns/rows to use, in order (repeat a
    column to widen a wing, leave one out to narrow it). Template rows in fg_rows -> Foreground, walk_rows -> walk
    layer, ground_rows -> Background (stacked on the ground: steps). Shadows: 45 under each column's lowest wall
    cell, 43 down the right side of the walk rows."""
    cols = list(cols) if cols is not None else sorted({k[0] for k in tpl})
    rows = list(rows) if rows is not None else sorted({k[1] for k in tpl})
    out, bottom = {}, {}
    for j, ty in enumerate(rows):
        L = "Foreground" if ty in fg_rows else walk if ty in walk_rows else "Background" if ty in ground_rows else None
        if L is None: continue
        for i, tx in enumerate(cols):
            v = tpl.get((tx, ty))
            if not v: continue
            out.setdefault(L, {})[(x0 + i, y0 + j)] = list(v)
            if L != "Background": bottom[x0 + i] = max(bottom.get(x0 + i, -1), y0 + j)
    if shadows:
        bg = out.setdefault("Background", {})
        for x, yb in bottom.items():
            if (x, yb + 1) not in out.get(walk, {}):
                bg.setdefault((x, yb + 1), []).append(f"{B}:{SH_BELOW}")
        right = max(bottom)
        for j, ty in enumerate(rows):
            if ty in walk_rows and (right, y0 + j) in out.get(walk, {}):
                _side(out, right + 1, y0 + j)
    return out


def remove(state, parts):
    """Take a builder's/place()'s output back off a State: whole cells on walk/Foreground layers, only its own tiles
    (shadows, steps) from Background stacks."""
    for L, cells in parts.items():
        for k, v in cells.items():
            cur = state.get(L, {}).get(k)
            if not cur: continue
            if L == "Background":
                rest = list(cur)
                for t in v:
                    if t in rest: rest.reverse(); rest.remove(t); rest.reverse()
                state[L][k] = rest
            elif cur == v:
                del state[L][k]


def double_door():
    """(left top, left bottom, right top, right bottom) as tile strings. The left leaf uses the mirrored door from the
    catalogue once Ryan adds it (building.door.left_leaf.*); until then both leaves are the plain door. Use this for
    any double door, including ones in placed templates (replace the left leaf's tiles)."""
    t, b = cat.tile("building.door.top"), cat.tile("building.door.bottom")
    return (cat.tile("building.door.left_leaf.top", "building.door.top"),
            cat.tile("building.door.left_leaf.bottom", "building.door.bottom"), t, b)


# ---- Gabled house: wings + a front gable that projects one row (Ryan's inn pieces, AldermereCenter x 52-55) ----------
GABLE_ROOF = [  # 4 columns: left valley, ridge left, ridge right, right valley (rows: top, slope, eave)
    [[67], [48, 68], [48, 70], [71]],
    [[19, 24, 74], [48], [48], [21, 34, 28, 76]],
    [[55, 79, 30, 79], [56], [56], [57, 83, 34, 83]],
]
GABLE_TOP_WALL = [[178, 62, 38], [179], [179], [180, 64, 42]]     # braces under the gable
GABLE_WIN_WALL = [[178], [179, 137, 138], [179, 137, 138], [180]]  # shuttered windows
DORMER3 = [[255, 75], [173, 261, 81]]
DOUBLE_DOOR_MIN_WIDTH = 12                                         # the inn is 12 wide                              # dormer on a 3-row red roof (inn wings)


def _frames():
    import mapio
    d = mapio.ec("tileset.describe", f"tileset={B}")
    idx2f = {t["index"]: t["frame"] for t in d["tiles"]}
    f2idx = {}
    for t in d["tiles"]: f2idx.setdefault(t["frame"], t["index"])
    return idx2f, f2idx


# Roof colours in Buildings_Exterior_001 (frame = row * 8 + column of the tileset PNG). Each colour keeps the red
# layout: the flat roof (columns 0-2) and the gable block (columns 3-7, valleys, ridges, small side gables, braces)
# sit lower down by a fixed number of rows. Straw's flat roof is 22 rows down but its gable block 24.
ROOF_SHIFT = {"teal": {"flat": 96, "gable": 96}, "straw": {"flat": 176, "gable": 192}}


def recolor(parts, kind):
    """Swap red roof/gable pieces for another colour's (teal, straw). Walls, windows, chimneys stay. A piece the
    other colour doesn't have (e.g. straw has no 3-row dormer) raises, naming it."""
    if kind == "red": return parts
    shift = ROOF_SHIFT[kind]
    idx2f, f2idx = _frames()
    def swap(t):
        base, _, off = t.partition("@")
        ts, i = base.rsplit(":", 1)
        if ts != B: return t
        f = idx2f[int(i)]; r, c = divmod(f, 8)
        part = "gable" if (r <= 11 and c >= 3) else "flat" if (r <= 2 and c <= 2) else None
        if part is None: return t
        n = f2idx.get(f + shift[part])
        if n is None: raise ValueError(f"no {kind} piece for {t}")
        return f"{B}:{n}" + (f"@{off}" if off else "")
    return {L: {k: [swap(t) for t in v] for k, v in cells.items()} for L, cells in parts.items()}


def mirror_piece(t):
    """The same roof piece for the other side of the house (Ryan: every gable piece has a left and a right version).
    Within the gable block, column c pairs with column 10 - c (3<->7, 4<->6); 5 is the middle. Returns None when the
    other side's cell is empty."""
    base, _, off = t.partition("@")
    ts, i = base.rsplit(":", 1)
    if ts != B: return t
    idx2f, f2idx = _frames()
    f = idx2f[int(i)]; r, c = divmod(f, 8)
    if c < 3: return t
    n = f2idx.get(r * 8 + (10 - c))
    return None if n is None else f"{B}:{n}" + (f"@{off}" if off else "")


def gabled_house(x0, y0, left, right, door="single", door_col=1, wing_wins=(), dormers=(), chimney=None, walk="Layer 1", kind="red"):
    # kind: "red", "teal" or "straw"
    """Red-roofed house: stone wings `left`/`right` wide (>= 2 each, 3-row roof, 3 wall rows) with a 4-wide timber front
    gable between them whose walls come one row further forward (the door is there). door: "single" (at gable column
    door_col, 0-3) or "double" (columns 1-2). wing_wins/dormers/chimney: column offsets across the whole house.
    Ryan: no double doors on smaller houses - "double" is refused under DOUBLE_DOOR_MIN_WIDTH (big/public buildings only).
    Returns (parts, door cells)."""
    out, W = {}, left + 4 + right
    if door == "double" and W < DOUBLE_DOOR_MIN_WIDTH:
        raise ValueError(f"double door on a {W}-wide house: smaller houses get a single door")
    g0, g1 = x0 + left, x0 + left + 4
    for j, (a, m, b) in enumerate(ROOF["red"]):
        for dx in range(W):
            x = x0 + dx
            if g0 <= x < g1:
                for t in GABLE_ROOF[j][x - g0]: _add(out, "Foreground", x, y0 + j, t)
            else:
                _add(out, "Foreground", x, y0 + j, a if dx == 0 else b if dx == W - 1 else m)
    for dx in dormers:
        x = x0 + dx
        assert not (g0 <= x < g1), "dormers go on the wings"
        for j, stack in ((1, DORMER3[0]), (2, DORMER3[1])):
            out["Foreground"][(x, y0 + j)] = [f"{B}:{t}" for t in stack]
    if chimney is not None: _add(out, "Foreground", x0 + chimney, y0, CHIMNEY)
    w = y0 + 3
    for dx in range(W):
        x = x0 + dx
        if g0 <= x < g1:
            i = x - g0
            for t in GABLE_TOP_WALL[i]: _add(out, "Foreground", x, w, t)
            for t in GABLE_WIN_WALL[i]: _add(out, "Foreground", x, w + 1, t)
            is_door = (door == "double" and i in (1, 2)) or (door == "single" and i == door_col)
            _add(out, walk, x, w + 2, DOOR_TOP if is_door else (TIMBER[3][0] if i == 0 else TIMBER[3][2] if i == 3 else TIMBER[3][1]))
            _add(out, walk, x, w + 3, DOOR_BOTTOM if is_door else FOUND[0] if i == 0 else FOUND[2] if i == 3 else FOUND[1])
        else:
            left_end, right_end = dx == 0 or x == g1, dx == W - 1 or x == g0 - 1
            e = WALL[0] if left_end else WALL[2] if right_end else WALL[1]
            f = FOUND[0] if left_end else FOUND[2] if right_end else FOUND[1]
            _add(out, "Foreground", x, w, e)
            _add(out, walk, x, w + 1, e)
            _add(out, walk, x, w + 2, f)
            if dx in wing_wins:
                _add(out, "Foreground", x, w, WIN_SMALL)
                _add(out, walk, x, w + 1, WIN_TALL[0]); _add(out, walk, x, w + 2, WIN_TALL[1])
    # shadows: under each column's lowest wall row; down the right side; beside the projecting gable
    bg = out.setdefault("Background", {})
    for dx in range(W):
        x = x0 + dx
        low = w + 3 if g0 <= x < g1 else w + 2
        bg.setdefault((x, low + 1), []).append(f"{B}:{SH_BELOW}")
    for r in (1, 2): _side(out, x0 + W, w + r)
    _side(out, g1, w + 3)
    doors = [(g0 + i, w + 3) for i in ((1, 2) if door == "double" else (door_col,))]
    if kind != "red":
        assert not dormers, "dormers on a 3-row roof are only known in red"
        assert kind in ROOF_SHIFT, kind
        out = recolor(out, kind)
    return out, doors


# ---- Mirroring a whole building (left <-> right) --------------------------------------------------------------------
_PAIR_ROWS_0_2 = {0, 1, 2, 7, 8, 25, 26, 27, 12, 13, 14, 22, 23, 24}   # flat roofs (red/teal/straw), walls, timber walls


def mirror_building(parts, x0, W):
    """Flip a building left to right inside x0..x0+W-1: cells swap sides, gable-block pieces become their other-side
    versions (mirror_piece), and the left/middle/right families (flat roofs, stone walls, foundations, timber walls)
    swap their end pieces. Doors, windows, chimneys and plaster stay as they are."""
    idx2f, f2idx = _frames()
    def flip(t):
        base, _, off = t.partition("@")
        ts, i = base.rsplit(":", 1)
        if ts != B: return t
        f = idx2f[int(i)]; r, c = divmod(f, 8)
        if c >= 3:
            m = mirror_piece(t)
            return m if m else t
        if r in _PAIR_ROWS_0_2 and c in (0, 2):
            n = f2idx.get(r * 8 + (2 - c))
            return f"{B}:{n}" + (f"@{off}" if off else "") if n is not None else t
        return t
    return {L: {(x0 + W - 1 - (x - x0), y): [flip(t) for t in v] for (x, y), v in cells.items()} for L, cells in parts.items()}


# ---- Ryan's tall front gable, between wings (the house he called "fantastic", AldermereCenter x 54-64) ------------
_TG = [  # gable columns 0-4, rows 0-9 (red); None = empty. Wing-side joins are filled in by tall_gable_house.
    [None, [3], [4], [14], None],
    [[10], [11], [12], [13], [5]],
    [[18], [19], [20], [21], [22]],
    ["J3L", [19, 68], [20], [49], "J3R"],
    ["J4L", [25], [112, 26], [27], "J4R"],
    ["J5L", [112, 31], [112, 32], [112, 33], "J5R"],
    [[112, 38], [112, 124], [112, 66], [112, 41], [112, 42]],
    [[178], [179], [179], [179], [180]],
    [[186], [187, 66], "DOOR_T", [187, 66], [188]],
    [[59], [60], "DOOR_B", [60], [61]],
]
_JOIN = {  # (wing on that side, no wing on that side)
    "J3L": ([67], [24, 46]), "J4L": ([24, 74], [24, 54]), "J5L": ([30, 80, 79], [30]),
    "J3R": ([71], [28, 50]), "J4R": ([28, 76], [28, 58]), "J5R": ([34, 82, 83], [34]),
}


def tall_gable_house(x0, y0, left, right, kind="red", wing_wins=(1,), chimney=True, walk="Layer 1", left_wins=None, right_wins=None):
    """Ryan's tall front gable (5 wide, rises 3 rows above the wings' roof, plaster triangle with a window, door in
    the middle) with stone wings `left` / `right` wide (0 = none) on a 3-row roof. Wing joins use the matching side's
    pieces. Side shadows go on the Background overlay, 6 px down. Returns (parts, door cell)."""
    out = {}
    g0 = x0 + left
    for r, row in enumerate(_TG):
        for c, v in enumerate(row):
            if v is None: continue
            if isinstance(v, str) and v.startswith("J"):
                has_wing = (left > 0) if v.endswith("L") else (right > 0)
                v = _JOIN[v][0 if has_wing else 1]
            elif v == "DOOR_T": v = [DOOR_TOP]
            elif v == "DOOR_B": v = [DOOR_BOTTOM]
            L = "Foreground" if r <= 7 else walk
            for t in v: _add(out, L, g0 + c, y0 + r, t)
    if chimney: _add(out, "Foreground", g0 + 1, y0 + 1, 36)
    for xs, wins in ((range(x0, g0), left_wins), (range(g0 + 5, g0 + 5 + right), right_wins)):
        xs = list(xs)
        wins = wing_wins if wins is None else wins
        for n, x in enumerate(xs):
            for j, (a, m, b) in enumerate(ROOF["red"]):
                _add(out, "Foreground", x, y0 + 3 + j, a if (n == 0 and x == x0) else b if (n == len(xs) - 1 and x == g0 + 4 + right) else m)
            e = WALL[0] if n == 0 else WALL[2] if n == len(xs) - 1 else WALL[1]
            f = FOUND[0] if n == 0 else FOUND[2] if n == len(xs) - 1 else FOUND[1]
            _add(out, "Foreground", x, y0 + 6, e); _add(out, walk, x, y0 + 7, e); _add(out, walk, x, y0 + 8, f)
            if n in wins:
                _add(out, "Foreground", x, y0 + 6, WIN_SMALL); _add(out, walk, x, y0 + 7, WIN_TALL[0]); _add(out, walk, x, y0 + 8, WIN_TALL[1])
    bg = out.setdefault("Background", {})
    W = left + 5 + right
    for x in range(x0, x0 + W):
        low = y0 + 9 if g0 <= x < g0 + 5 else y0 + 8
        bg.setdefault((x, low + 1), []).append(f"{B}:{SH_BELOW}")
    xr = x0 + W
    for y in ((y0 + 7, y0 + 8) if right else (y0 + 8, y0 + 9)): _side(out, xr, y)
    if right: _side(out, g0 + 5, y0 + 9)
    if kind != "red": out = recolor(out, kind)
    return out, (g0 + 2, y0 + 9)
