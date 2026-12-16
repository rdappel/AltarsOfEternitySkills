import catalogue as cat
_P = cat.entry("path.worn")
_J = cat.entry("road.junction.rocks")
_RB = cat.entry("road.border.east")["tiles"]

"""Worn cobblestone paths from the lower part of the Exterior tileset (on Background).

Q: set of path cells (at least 2 wide everywhere). virtual: cells treated as path when choosing pieces but not painted
(a door's wall row so the path runs right up to the door; the road column where a path joins a road).
"""

def piece(Q, x, y):
    i = lambda a, b: (a, b) in Q
    N, S, W, E = i(x, y-1), i(x, y+1), i(x-1, y), i(x+1, y)
    if not N and not S: raise ValueError(f"path {x},{y} is one tile tall")
    if not W and not E: raise ValueError(f"path {x},{y} is one tile wide")
    if not N and not W: return _P["nw"]
    if not N and not E: return _P["ne"]
    if not S and not W: return _P["sw"]
    if not S and not E: return _P["se"]
    if not N: return _P["n"]
    if not S: return _P["s"]
    if not W: return _P["w"]
    if not E: return _P["e"]
    if not i(x+1, y-1): return _P["inner_ne"]   # inner corners: the open diagonal
    if not i(x-1, y-1): return _P["inner_nw"]
    if not i(x+1, y+1): return _P["inner_se"]
    if not i(x-1, y+1): return _P["inner_sw"]
    return _P["c"]


def tiles(Q, virtual=()):
    """(x,y) -> ["Exterior:n"] for every real path cell."""
    QQ = set(Q) | set(virtual)
    return {(x, y): [f"{_P['tileset']}:{piece(QQ, x, y)}"] for (x, y) in Q}


def lane(x0, x1, top, height):
    """A wavy lane: top(x) and height(x) are functions (or ints)."""
    f = lambda v, x: v(x) if callable(v) else v
    return {(x, y) for x in range(x0, x1 + 1) for y in range(f(top, x), f(top, x) + f(height, x))}


def rect(x0, y0, x1, y1):
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


def road_junction(Q, border_x, rows, east=True):
    """Where a path meets the Cobblestone road (Ryan's fix, AldermereNorth 2026-12-04): the road's border column keeps
    its border (C7+C18 on the east side) and gets the path piece stacked *under* it, chosen as if the path carried on
    into the road; wear rocks are random: usually none, sometimes one (C17 top row two cells in, or C16 bottom row one cell in), rarely both.
    Q: the path cells (not including the border column). rows: the path's rows at the junction.
    Returns {(x,y): [tiles]} for the border cells (replace) and {(x,y): [tile]} caps (stack on the path piece).
    Only the east border (road west of the path) has been seen so far."""
    if not east: raise NotImplementedError("west-side junction not seen yet: study Ryan's first")
    step = 1
    QQ = set(Q) | {(border_x, y) for y in rows} | {(border_x - step, y) for y in rows}
    border = {(border_x, y): [f"{_P['tileset']}:{piece(QQ, border_x, y)}", *_RB] for y in rows}
    # Ryan (2026-12-04): usually no rock at a join, occasionally one, very rarely two
    import random
    roll = random.random()
    top, bottom = (border_x + 2, min(rows)), (border_x + 1, max(rows))
    if roll < 0.70: caps = {}
    elif roll < 0.95: caps = dict([random.choice([(top, [_J["top"]]), (bottom, [_J["bottom"]])])])
    else: caps = {top: [_J["top"]], bottom: [_J["bottom"]]}
    return border, caps


def misaligned(Q):
    """Ryan: where a path's band shifts up or down by one row, the two halves only touch along one row and the
    pieces don't line up (a top-edge piece beside a bottom-edge piece). Returns such neighbouring pairs; fix by
    adding a transition column/row where both bands are path (the path is one row taller there)."""
    i = lambda a, b: (a, b) in Q
    bad = []
    for (x, y) in Q:
        if i(x + 1, y):   # left/right neighbours: one has only the row below, the other only the row above
            a, b = (i(x, y - 1), i(x, y + 1)), (i(x + 1, y - 1), i(x + 1, y + 1))
            if a in ((False, True), (True, False)) and b == (a[1], a[0]): bad.append(((x, y), (x + 1, y)))
        if i(x, y + 1):
            a, b = (i(x - 1, y), i(x + 1, y)), (i(x - 1, y + 1), i(x + 1, y + 1))
            if a in ((False, True), (True, False)) and b == (a[1], a[0]): bad.append(((x, y), (x, y + 1)))
    return bad


def double_corners(Q):
    """Cells with two open diagonals: the tileset has no piece for them, so one corner stays square (BeyondTheGate,
    2026-12-16, on a 2-high diagonal lane). Returns them; fix by adding the path cell on one of the open diagonals."""
    i = lambda a, b: (a, b) in Q
    return sorted((x, y) for (x, y) in Q if i(x, y-1) and i(x, y+1) and i(x-1, y) and i(x+1, y)
                  and sum(not i(x + a, y + b) for a in (-1, 1) for b in (-1, 1)) > 1)
