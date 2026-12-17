"""Reads a PNG's pixels with the standard library only (no interlacing; palette, RGB and RGBA)."""
import struct
import zlib

CHANNELS = {2: 3, 3: 1, 6: 4}
CLEAR = (0, 0, 0, 0)


def pixels_from_bytes(data):
    """(width, height, [RGBA...]); every fully clear pixel is CLEAR, so two sheets compare by what shows."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    at, packed, palette, alphas = 8, b"", b"", b""
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + size]
        at += 12 + size
        if kind == b"IHDR":
            width, height, depth, color, _, _, interlaced = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            packed += body
        elif kind == b"PLTE":
            palette = body
        elif kind == b"tRNS":
            alphas = body
    if color not in CHANNELS or interlaced or (depth != 8 and color != 3):
        raise ValueError(f"PNG kind not supported (color type {color}, depth {depth}, interlaced {interlaced})")

    raw = zlib.decompress(packed)
    stride = (width * CHANNELS[color] * depth + 7) // 8
    step = max(1, CHANNELS[color] * depth // 8)
    above, out, at = bytearray(stride), [], 0
    for _ in range(height):
        row = bytearray(raw[at + 1:at + 1 + stride])
        _unfilter(raw[at], row, above, step)
        at += 1 + stride
        above = row
        if color == 3:
            mask = (1 << depth) - 1
            for x in range(width):
                index = (row[x * depth // 8] >> (8 - depth - x * depth % 8)) & mask
                alpha = alphas[index] if index < len(alphas) else 255
                out.append((*palette[index * 3:index * 3 + 3], alpha) if alpha else CLEAR)
        elif color == 6:
            out.extend(tuple(row[i:i + 4]) if row[i + 3] else CLEAR for i in range(0, stride, 4))
        else:
            out.extend((*row[i:i + 3], 255) for i in range(0, stride, 3))
    return width, height, out


def pixels(path):
    with open(path, "rb") as file:
        return pixels_from_bytes(file.read())


def _unfilter(kind, row, above, step):
    for x in range(len(row)):
        left = row[x - step] if x >= step else 0
        up = above[x]
        corner = above[x - step] if x >= step else 0
        if kind == 1:
            row[x] = (row[x] + left) & 255
        elif kind == 2:
            row[x] = (row[x] + up) & 255
        elif kind == 3:
            row[x] = (row[x] + (left + up) // 2) & 255
        elif kind == 4:
            guess = left + up - corner
            by_left, by_up, by_corner = abs(guess - left), abs(guess - up), abs(guess - corner)
            nearest = left if by_left <= by_up and by_left <= by_corner else up if by_up <= by_corner else corner
            row[x] = (row[x] + nearest) & 255
