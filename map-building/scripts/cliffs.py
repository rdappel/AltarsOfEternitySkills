"""Cliff autotiler for the Exterior tileset (rules: AltarsOfEternity/docs/MAP_AUTHORING_RULES.md).

A level is a set P of (x, y) cells (its walkable top). autotile(P) -> (up, lo): dicts (x,y) -> [Exterior tile ids].
`up` goes on the level's own layer (edges, corners, inner corners); `lo` on the layer below (the south faces).
"""

FACE_TOPS = (17, 18, 19, 20, 21, 22, 23)


def autotile(P):
    inn = lambda x, y: (x, y) in P
    up, lo, kind = {}, {}, {}
    for (x, y) in P:  # inner corners: all four neighbours in, one diagonal out
        if not (inn(x, y-1) and inn(x, y+1) and inn(x-1, y) and inn(x+1, y)):
            continue
        if not inn(x-1, y-1): kind[(x, y)] = 45
        elif not inn(x+1, y-1): kind[(x, y)] = 46
        elif not inn(x+1, y+1): kind[(x, y)] = 49
        elif not inn(x-1, y+1): kind[(x, y)] = 48
    for (x, y) in P:
        if (x, y) in kind: continue
        N, S, W, E = inn(x, y-1), inn(x, y+1), inn(x-1, y), inn(x+1, y)
        if not N and not S: raise ValueError(f"cell {x},{y} is one tile tall")
        if not W and not E: raise ValueError(f"cell {x},{y} is one tile wide")
        if not S:
            if not W: kind[(x, y)] = 20 if kind.get((x+1, y)) == 48 else 17
            elif not E: kind[(x, y)] = 23 if kind.get((x-1, y)) == 49 else 19
            elif kind.get((x-1, y)) == 49: kind[(x, y)] = 21
            elif kind.get((x+1, y)) == 48: kind[(x, y)] = 22
            else: kind[(x, y)] = 18
        elif not N:
            if not W: kind[(x, y)] = 14 if kind.get((x+1, y)) == 45 else 6
            elif not E: kind[(x, y)] = 15 if kind.get((x-1, y)) == 46 else 8
            elif kind.get((x-1, y)) == 46: kind[(x, y)] = 16
            elif kind.get((x+1, y)) == 45: kind[(x, y)] = 13
            else: kind[(x, y)] = 7
        elif not W: kind[(x, y)] = 11
        elif not E: kind[(x, y)] = 12
    for (x, y), t in list(kind.items()):  # neighbours decided before their inner corner
        if t in (17, 18) and kind.get((x+1, y)) == 48 and not inn(x-1, y): kind[(x, y)] = 20
        if t == 18 and kind.get((x+1, y)) == 48: kind[(x, y)] = 22
        if t in (18, 19) and kind.get((x-1, y)) == 49: kind[(x, y)] = 23 if not inn(x+1, y) else 21
        if t == 7 and kind.get((x-1, y)) == 46: kind[(x, y)] = 16
        if t == 8 and kind.get((x-1, y)) == 46: kind[(x, y)] = 15
        if t == 7 and kind.get((x+1, y)) == 45: kind[(x, y)] = 13
        if t == 6 and kind.get((x+1, y)) == 45: kind[(x, y)] = 14
    below = {17: [33], 20: [33], 18: [34], 19: [35], 23: [35], 21: [34, 29], 22: [34, 30]}
    for (x, y), t in kind.items():
        if t in FACE_TOPS or t in (48, 49):
            lo[(x, y)] = [t]
            if t in below: lo[(x, y+1)] = below[t]
        elif t in (45, 46):
            up[(x, y)] = [0, t]  # grass stacked under inner corners
        else:
            up[(x, y)] = [t]
    return up, lo


def level(P, above=()):
    """Autotile a level with higher pieces running past its back: include them, then drop the cells they cover."""
    allP = set(P).union(*above) if above else set(P)
    up, lo = autotile(allP)
    cover = set().union(*above) if above else set()
    return ({k: v for k, v in up.items() if k not in cover}, {k: v for k, v in lo.items() if k not in cover})


def corner_over_face(up, lo):
    """Ryan's rule: no north-side edge/corner directly on a face top (columns >= 3 tall). Returns offending cells."""
    tops = {k for k, v in lo.items() if v[0] in FACE_TOPS}
    return sorted(k for k, v in up.items() if v[-1] in (6, 7, 8, 13, 14, 15, 16) and (k[0], k[1] + 1) in tops)


def straight_runs(up, lo, limit=4):
    """Rows/columns of identical edge or face pieces longer than `limit` (Ryan: no straight runs over 4)."""
    bad, allp = [], {**up, **lo}
    for (x, y), v in allp.items():
        t = v[-1]
        if t in (7, 18, 34):
            n = 1
            while allp.get((x + n, y), [None])[-1] == t: n += 1
            if n > limit and allp.get((x - 1, y), [None])[-1] != t: bad.append((x, y, t, n))
        if t in (11, 12):
            n = 1
            while allp.get((x, y + n), [None])[-1] == t: n += 1
            if n > limit and allp.get((x, y - 1), [None])[-1] != t: bad.append((x, y, t, n))
    return bad


def mask(rows, x0, y0):
    """ASCII mask ('#' = in) -> cell set."""
    return {(x0 + dx, y0 + dy) for dy, row in enumerate(rows) for dx, ch in enumerate(row) if ch == "#"}


def to_tiles(d, tileset="Exterior"):
    return {k: [f"{tileset}:{t}" for t in v] for k, v in d.items()}


def tight_curves(lo):
    """Ryan: two curved face ends back to back (a 2-wide dip or bump: a left-end face piece right next to a right-end
    one) look wrong; put at least one straight face piece (18) between them. Returns the offending left cells."""
    left, right = (17, 20), (19, 23)
    return sorted(k for k, v in lo.items() if v[0] in left and lo.get((k[0] + 1, k[1]), [None])[0] in right)


def bank_joins(cells):
    """Water banks whose curved end doesn't meet the piece beside it. cells: one layer's {(x, y): ["Tileset:n", ...]}.
    Water 3 / 6 (over 4 / 7) go beside a flat face (Exterior 18/21/22), 9 / 12 (over 10 / 13) beside the next step
    (48 / 49). Returns [(cell, piece there, piece wanted)]; checked on Ryan's banks on BeyondTheGate, 2026-12-16."""
    flat = {"Exterior:18", "Exterior:21", "Exterior:22"}
    wrong = {"Water:9": (1, flat, "Water:3"), "Water:3": (1, {"Exterior:48"}, "Water:9"),
             "Water:12": (-1, flat, "Water:6"), "Water:6": (-1, {"Exterior:49"}, "Water:12")}
    top = lambda k: cells[k][-1].split("@")[0] if cells.get(k) else None
    return [(k, top(k), wrong[top(k)][2]) for k in sorted(cells)
            if top(k) in wrong and top((k[0] + wrong[top(k)][0], k[1])) in wrong[top(k)][1]]
