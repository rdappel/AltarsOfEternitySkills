"""Read Ryan's live map through Claude Control and turn a planned state into one batch.

State: {layer_name: {(x, y): ["Tileset:index", ...]}} (bottom of the stack first), exactly as map.cells returns it.
Plan by copying the state, changing it, then diff_ops(before, after) -> ops; run_batch() sends them atomically.
Standard library only.
"""
import copy, json, os, subprocess, tempfile

EDITOR = r"C:\Users\Ryan\Desktop\Game Projects\RPG\KE.Editor"
CLIENT = os.path.join(EDITOR, r"tools\EditorClient\bin\Release\net10.0\EditorClient.dll")


class NoConnection(RuntimeError):
    """The client couldn't open the editor's pipe, so nothing was sent."""


def ec(op, *args, timeout=120, busy_retries=10, connect_wait=60):
    """Run one EditorClient op (key=value args). Returns the parsed JSON; raises on exit != 0.
    `busy` (Ryan mid-drag or in a dialog) is retried a few times, 3 s apart; nothing is applied while busy.
    The editor answers one client at a time, so with several agents at work a connection can fail while control is on:
    that is retried for `connect_wait` seconds (nothing was sent, so it is safe) before control counts as off."""
    import random, time
    give_up = time.monotonic() + connect_wait
    busy = 0
    while True:
        try:
            return _ec(op, *args, timeout=timeout)
        except NoConnection:
            if time.monotonic() >= give_up: raise
            time.sleep(random.uniform(0.2, 1.0))
        except RuntimeError as e:
            if '"busy"' not in str(e) or busy >= busy_retries: raise
            busy += 1
            time.sleep(3)


def _ec(op, *args, timeout=120):
    cmd = ["dotnet", CLIENT, "--compact", "--timeout", str(timeout), op, *args]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=EDITOR)
    if p.returncode == 3:
        raise NoConnection("Claude Control is off, or the editor stayed busy with other clients: ask Ryan to turn on Tools > Claude Control > Allow")
    out = p.stdout.strip()
    data = json.loads(out) if out.startswith("{") else None
    if p.returncode != 0 or not data or not data.get("ok"):
        raise RuntimeError(f"{op} failed ({p.returncode}): {out or p.stderr}")
    return data["result"]


def tile_str(t):
    """'Tileset:index', plus '@dx,dy' for a nudged tile (Ryan's Shift+drag offsets, e.g. side shadows 6 px down), plus
    '@vN' when the editor reports a variant (tiles with alternates, e.g. Exterior grass 0: the look it was painted with).
    A plain 'Tileset:index' (no '@v') paints as the Brush does (random variant)."""
    s = f"{t['tileset']}:{t['tile']}"
    ox, oy = t.get("offsetX", 0), t.get("offsetY", 0)
    s += f"@{ox},{oy}" if ox or oy else ""
    return s + (f"@v{t['variant']}" if t.get("variant") is not None else "")


def parse(t):
    """'Tileset:index[@dx,dy][@vN]' -> (tileset, index, dx, dy, variant or None)."""
    base, *extras = t.split("@")
    ts, i = base.rsplit(":", 1)
    ox = oy = 0; var = None
    for e in extras:
        if e.startswith("v"): var = int(e[1:])
        else: ox, oy = (int(v) for v in e.split(","))
    return ts, int(i), ox, oy, var


def base(t):
    """The bare 'Tileset:index' of a tile string (no nudge, no variant)."""
    return t.split("@")[0]


def make(ts, i, ox=0, oy=0, var=None):
    """The tile string for these parts (inverse of parse)."""
    return f"{ts}:{i}" + (f"@{ox},{oy}" if ox or oy else "") + (f"@v{var}" if var is not None else "")


def nudged(tile, dx=0, dy=0):
    """A tile string with a nudge: nudged('Buildings_Exterior_001:43', 0, 6). Keeps a variant suffix."""
    ts, i, _, _, var = parse(tile)
    return make(ts, i, dx, dy, var)


def layers(map_name):
    return [l["name"] for l in ec("map.describe", f"map={map_name}")["layers"]]


def read(map_name, x, y, w, h, names=None):
    """Read a rectangle of every (or the named) layer into a State."""
    st = {}
    for n in names or layers(map_name):
        # As a JSON string: a bare layer=1 is the layer at index 1, not the layer called "1" (BeyondTheGate).
        r = ec("map.cells", f"map={map_name}", f"layer={json.dumps(n)}", f"x={x}", f"y={y}", f"width={w}", f"height={h}", "format=list")
        st[n] = {(c["x"], c["y"]): [tile_str(t) for t in c["tiles"]] for c in r["cells"]}
    st["_box"] = (x, y, w, h)
    return st


def clone(st):
    return copy.deepcopy(st)


def diff_ops(map_name, before, after):
    """Ops turning `before` into `after`: a changed cell is erased and its whole stack repainted bottom-up, each tile
    with its nudge and (when the string carries '@vN') its variant, so moved tiles keep their look."""
    ops = []
    for L in after:
        if L.startswith("_"): continue
        a_, b_ = before.get(L, {}), after[L]
        for (x, y) in sorted(set(a_) | set(b_), key=lambda k: (k[1], k[0])):
            a, b = a_.get((x, y)), b_.get((x, y))
            if a == b:
                continue
            if a:
                ops.append({"op": "tiles.erase", "args": {"map": map_name, "layer": L, "x": x, "y": y}})
            for t in b or []:
                ts, i, ox, oy, var = parse(t)
                a = {"map": map_name, "layer": L, "tileset": ts, "tile": i, "x": x, "y": y}
                if var is not None:
                    a["variant"] = var          # keep the look it had; a plain new tile paints as the Brush does
                if ox or oy:
                    a.update(offsetX=ox, offsetY=oy)
                ops.append({"op": "tiles.paint", "args": a})
    return ops


def run_batch(ops, path=None, timeout=600):
    """Send ops as one atomic batch (all or nothing; Ryan's Ctrl+Z takes it back). Returns the step count."""
    if not ops:
        return 0
    # A file of its own per batch: agents working at the same time must never send each other's ops.
    own = path is None
    if own:
        fd, path = tempfile.mkstemp(prefix="claude-map-batch-", suffix=".json")
        os.close(fd)
    try:
        with open(path, "w") as f:
            json.dump({"atomic": True, "ops": ops}, f)
        return ec("batch", path, timeout=timeout)["steps"]
    finally:
        if own:
            os.remove(path)


def render(map_name, out, x=None, y=None, w=None, h=None, scale=1, **flags):
    """render.map to a PNG (view it with the Read tool). flags: grid, coords, tags, neighbors, layers, ..."""
    args = [f"map={map_name}", f"scale={scale}", f"out={out}"]
    if x is not None:
        args += [f"x={x}", f"y={y}", f"width={w}", f"height={h}"]
    args += [f"{k}={json.dumps(v) if not isinstance(v, str) else v}".replace("True", "true").replace("False", "false") for k, v in flags.items()]
    return ec("render.map", *args)["path"]


def show(st, layer, x0, x1, y0, y1, width=9):
    """Print a layer as a grid (short tileset prefixes) for checking plans by eye."""
    ab = {"Exterior": "E", "Tileset2": "T", "Buildings_Exterior_001": "B", "Cobblestone": "C", "CobblestoneBroken": "K"}
    print("    " + "".join(str(x).rjust(width) for x in range(x0, x1)))
    for y in range(y0, y1):
        row = ""
        for x in range(x0, x1):
            c = st.get(layer, {}).get((x, y))
            s = "|".join(ab.get(t.rsplit(":", 1)[0], t[:3]) + t.rsplit(":", 1)[1] for t in c) if c else "."
            row += s.rjust(width)
        print(f"{y:>3} " + row)


# ---- Don't clobber Ryan's edits ---------------------------------------------------------------------------------
# The ledger remembers, per map, the exact stack I last wrote to every cell I've changed. A cell whose live stack no
# longer matches the ledger was edited by Ryan since: leave it alone unless he asked for that cell to change.
LEDGER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "ledger")


def _ledger_path(map_name):
    return os.path.join(LEDGER_DIR, f"{map_name}.json")


def ledger(map_name):
    p = _ledger_path(map_name)
    if not os.path.exists(p): return {}
    raw = json.load(open(p))
    return {L: {tuple(map(int, k.split(","))): v for k, v in cells.items()} for L, cells in raw.items()}


def _save_ledger(map_name, led):
    os.makedirs(LEDGER_DIR, exist_ok=True)
    json.dump({L: {f"{x},{y}": v for (x, y), v in cells.items()} for L, cells in led.items()}, open(_ledger_path(map_name), "w"))


def ryan_edits(map_name, state):
    """Cells (layer, (x,y)) in `state` (a fresh read) that differ from what I last wrote there: Ryan's edits."""
    led, out = ledger(map_name), set()
    for L, cells in led.items():
        for k, mine in cells.items():
            if k in state.get(L, {}) or _in_read(state, L, k):
                if not _same(mine or None, state.get(L, {}).get(k)):
                    out.add((L, k))
    return out


def _same(mine, live):
    """Ledger stack vs live stack. Entries written before variants were tracked have no '@v': for those tiles the
    live variant is ignored (anything else, including a nudge or a variant the ledger did record, must match)."""
    if mine == live: return True
    if not mine or not live or len(mine) != len(live): return False
    return all(m == l or ("@v" not in m and l.split("@v")[0] == m) for m, l in zip(mine, live))


def _in_read(state, L, k):
    box = state.get("_box")
    return bool(box) and box[0] <= k[0] < box[0] + box[2] and box[1] <= k[1] < box[1] + box[3] and L in state


def protect(map_name, before, after):
    """Put Ryan's edited cells back into `after` (undo my plan for them). Returns the list it protected."""
    kept = []
    for (L, k) in ryan_edits(map_name, before):
        if after.get(L, {}).get(k) != before.get(L, {}).get(k):
            if before[L].get(k) is None: after[L].pop(k, None)
            else: after[L][k] = list(before[L][k])
            kept.append((L, k))
    return kept


def safe_batch(map_name, before, after, allow=(), timeout=600, pre=(), live_names=None):
    """The only way to send edits:
    1. cells Ryan edited since my last write are kept as he left them (unless listed in `allow` as (layer,(x,y)));
    2. right before sending, every cell to change is re-read; one that moved since `before` was read is skipped
       (Ryan is working at the same time) and reported;
    3. what I wrote is recorded in the ledger.
    `pre`: layer ops (layer.rename / layer.add / layer.move ...) sent first in the same atomic batch, for a re-layering.
    `before`/`after` then use the layer names as they will be after `pre`; `live_names` maps each of those names to the
    layer's name on the map now (e.g. {"Layer 1": "Background", "Background": None}); None (or a name the map doesn't
    have) marks a layer that `pre` adds: it counts as empty now. Layers not listed keep their names.
    Returns (steps, protected, conflicts)."""
    allow = set(allow)
    names = {L: (live_names or {}).get(L, L) for L in after if not L.startswith("_")}
    back = {n: L for L, n in names.items() if n}
    as_live = {names[L]: v for L, v in before.items() if L in names and names[L]}
    if "_box" in before: as_live["_box"] = before["_box"]
    protected = []
    for (L, k) in {(back[n], k) for n, k in ryan_edits(map_name, as_live) if n in back} - allow:
        if after.get(L, {}).get(k) != before.get(L, {}).get(k):
            if before[L].get(k) is None: after[L].pop(k, None)
            else: after[L][k] = list(before[L][k])
            protected.append((L, k))
    changed = [(L, k) for L in after if not L.startswith("_") for k in set(before.get(L, {})) | set(after[L]) if before.get(L, {}).get(k) != after[L].get(k)]
    conflicts = []
    if changed:
        xs, ys = [k[0] for _, k in changed], [k[1] for _, k in changed]
        present = set(layers(map_name))
        want = sorted({names[L] for L, _ in changed if names[L] in present})
        raw = read(map_name, min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, want) if want else {}
        now = {L: raw.get(names[L], {}) for L in names}
        for (L, k) in changed:
            if now[L].get(k) != before.get(L, {}).get(k):
                conflicts.append((L, k))
                if now[L].get(k) is None: after[L].pop(k, None)
                else: after[L][k] = list(now[L][k])
                before.setdefault(L, {})
                if now[L].get(k) is None: before[L].pop(k, None)
                else: before[L][k] = list(now[L][k])
    ops = list(pre) + diff_ops(map_name, before, after)
    steps = run_batch(ops, timeout=timeout)
    # record what the editor actually holds now (it drops tiles hidden under an opaque one, so the plan can differ)
    led = ledger(map_name)
    touched = [(L, k) for L in after if not L.startswith("_") for k in set(before.get(L, {})) | set(after[L])
               if before.get(L, {}).get(k) != after[L].get(k)]
    if touched:
        xs, ys = [k[0] for _, k in touched], [k[1] for _, k in touched]
        live = read(map_name, min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, sorted({L for L, _ in touched}))
        for (L, k) in touched:
            led.setdefault(L, {})[k] = live[L].get(k)
    _save_ledger(map_name, led)
    return steps, protected, conflicts


def seed_ledger(map_name, cells):
    """Record cells as 'mine as they are now' (for work done before the ledger existed)."""
    led = ledger(map_name)
    for L, d in cells.items():
        for k, v in d.items(): led.setdefault(L, {})[k] = v
    _save_ledger(map_name, led)
