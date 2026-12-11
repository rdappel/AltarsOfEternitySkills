"""Move everything in a region up (or down) one level: Layer N -> Layer N+1 for N in 1..3 (Foreground and
Background stay). Used when a region becomes higher ground (AldermereNorth wall, 2026-12-04)."""


def shift_up(state, cells, walk_layers=("Layer 1", "Layer 2", "Layer 3", "Layer 4")):
    moved = 0
    for c in cells:
        stack = [state.get(L, {}).get(c) for L in walk_layers]
        if not any(stack[:-1]): continue
        if stack[-1]: raise ValueError(f"{walk_layers[-1]} already used at {c}")
        for i, L in enumerate(walk_layers):
            v = stack[i - 1] if i > 0 else None
            if v: state.setdefault(L, {})[c] = v
            else: state.get(L, {}).pop(c, None)
        moved += 1
    return moved


def shift_one(state, cells, src, dst):
    """Move one layer's tiles to another for the given cells (raising things one level inside an existing plateau,
    e.g. Layer 2 -> Layer 3). Refuses if dst already holds a tile there."""
    moved = 0
    for c in cells:
        v = state.get(src, {}).get(c)
        if not v: continue
        if state.get(dst, {}).get(c): raise ValueError(f"{dst} already used at {c}")
        state.setdefault(dst, {})[c] = state[src].pop(c)
        moved += 1
    return moved
