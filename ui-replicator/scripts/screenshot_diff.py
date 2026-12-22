#!/usr/bin/env python3
"""Compare two PNG screenshots and report the percentage of differing pixels.

Usage: screenshot_diff.py <original.png> <replica.png> [--out diff.png] [--threshold 24]

- Images of different size are compared on a shared grid (replica resampled to original size, nearest).
- A pixel "differs" when max channel delta > threshold (default 24 of 255).
- Also prints a 4x4 region breakdown so you know WHERE to fix (top-left ... bottom-right).
Uses Pillow when installed; otherwise a built-in pure-Python PNG decoder (8-bit, non-interlaced).
Exit code 0 always; read the printed numbers. Rule of thumb: <8% very close, 8-15% acceptable, >15% fix.
"""
import struct
import sys
import zlib


def _read_png_pure(path):
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: not a PNG")
    pos, idat, plte, trns = 8, b"", None, None
    w = h = depth = ctype = interlace = None
    while pos < len(data):
        ln, = struct.unpack(">I", data[pos:pos + 4]); typ = data[pos + 4:pos + 8]; body = data[pos + 8:pos + 8 + ln]; pos += 12 + ln
        if typ == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif typ == b"PLTE":
            plte = body
        elif typ == b"tRNS":
            trns = body
        elif typ == b"IDAT":
            idat += body
        elif typ == b"IEND":
            break
    if depth != 8 or interlace:
        raise ValueError(f"{path}: only 8-bit non-interlaced PNG supported without Pillow (pip install pillow)")
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = w * ch
    out = bytearray(h * stride)
    prev = bytearray(stride)
    i = 0
    for y in range(h):
        f = raw[i]; i += 1
        line = bytearray(raw[i:i + stride]); i += stride
        for x in range(stride):
            a = line[x - ch] if x >= ch else 0
            b = prev[x]
            c = prev[x - ch] if x >= ch else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line
    px = []
    for k in range(0, len(out), ch):
        if ctype == 2 or ctype == 6:
            px.append((out[k], out[k + 1], out[k + 2]))
        elif ctype == 0 or ctype == 4:
            px.append((out[k],) * 3)
        else:
            j = out[k] * 3
            px.append((plte[j], plte[j + 1], plte[j + 2]))
    return w, h, px


def read(path):
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        return im.width, im.height, list(im.getdata())
    except ImportError:
        return _read_png_pure(path)


def write_png(path, w, h, px):
    raw = b"".join(b"\x00" + bytes(v for p in px[y * w:(y + 1) * w] for v in p) for y in range(h))
    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        sys.exit(2)
    thr = int(a[a.index("--threshold") + 1]) if "--threshold" in a else 24
    out = a[a.index("--out") + 1] if "--out" in a else None
    w1, h1, p1 = read(a[0])
    w2, h2, p2 = read(a[1])
    # downscale both to max 640 wide grid for speed
    gw = min(640, w1); gh = max(1, round(h1 * gw / w1))
    def sample(w, h, p, x, y):
        return p[min(h - 1, y * h // gh) * w + min(w - 1, x * w // gw)]
    diff = 0
    regions = [[0] * 4 for _ in range(4)]
    vis = []
    for y in range(gh):
        for x in range(gw):
            c1 = sample(w1, h1, p1, x, y); c2 = sample(w2, h2, p2, x, y)
            d = max(abs(c1[0] - c2[0]), abs(c1[1] - c2[1]), abs(c1[2] - c2[2]))
            if d > thr:
                diff += 1
                regions[y * 4 // gh][x * 4 // gw] += 1
                vis.append((255, 0, 80))
            else:
                g = (c1[0] + c1[1] + c1[2]) // 6 + 128
                vis.append((g, g, g))
    total = gw * gh
    print(f"original {w1}x{h1}, replica {w2}x{h2}, aspect delta {abs(w1 / h1 - w2 / h2):.3f}")
    print(f"diff pixels: {diff / total * 100:.2f}%  (threshold {thr})")
    cell = total / 16
    print("region diff % (rows top->bottom, cols left->right):")
    for r in regions:
        print("  " + "  ".join(f"{v / cell * 100:5.1f}" for v in r))
    if out:
        write_png(out, gw, gh, vis)
        print(f"diff image -> {out}")


if __name__ == "__main__":
    main()
