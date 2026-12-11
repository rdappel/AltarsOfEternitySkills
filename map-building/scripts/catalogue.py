"""Read data/tiles.json: tile(name) -> 'Tileset:index' (falls back along 'fallback' when a tile isn't there yet)."""
import json, os
_C = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "tiles.json")))


def entry(name):
    return _C[name]


def tile(name, fallback=None):
    t = _C.get(name, {}).get("tile")
    return t if t else (tile(fallback) if fallback else None)


def ids(name, key):
    """Plain ids from an entry's list field (e.g. ids('building.stone.wall', 'lmr'))."""
    return _C[name][key]
