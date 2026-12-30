"""TIM pictures: find them in a block of data, decode them, write pixels back.

    python tools/tim.py DISC.bin [...]     list every different picture on the discs
                                           (PART=i/n in the environment: only every n-th file)
"""
import struct
from collections import namedtuple

Tim = namedtuple('Tim', 'at bpp cx cy ccols crows clut x y w h pixels size')   # w = pixels; clut, pixels = offsets from `at`


def parse(d, at):
    if d[at:at + 4] != b'\x10\0\0\0' or at + 20 > len(d): return
    flag, = struct.unpack_from('<I', d, at + 4)
    if flag not in (0, 1, 2, 8, 9): return
    p = at + 8; cx = cy = cc = cr = 0; clut = None
    if flag & 8:
        n, cx, cy, cc, cr = struct.unpack_from('<IHHHH', d, p)
        if n != 12 + cc * cr * 2 or cx + cc > 1024 or cy + cr > 512 or not cc: return
        clut = p + 12 - at; p += n
    if p + 12 > len(d): return
    n, x, y, w, h = struct.unpack_from('<IHHHH', d, p)
    # the stated size is sometimes a few bytes off
    if abs(n - 12 - w * h * 2) > 16 or not w * h or x + w > 1024 or y + h > 1024 or p + 12 + w * h * 2 > len(d): return
    bpp = (4, 8, 16)[flag & 3]
    return Tim(at, bpp, cx, cy, cc, cr, clut, x, y, w * 16 // bpp, h, p + 12 - at, p + 12 + w * h * 2 - at)


def scan(d):
    p = d.find(b'\x10\0\0\0')
    while p >= 0:
        t = p % 4 == 0 and parse(d, p)
        if t: yield t; p += t.size - 1
        p = d.find(b'\x10\0\0\0', p + 1)


def indexes(d, t):
    """Pixel values, row after row."""
    q = d[t.at + t.pixels:t.at + t.pixels + t.w * t.h * t.bpp // 8]
    if t.bpp == 4: return [v for b in q for v in (b & 15, b >> 4)]
    return list(q) if t.bpp == 8 else list(struct.unpack('<%dH' % (len(q) // 2), q))


def pack(t, values):
    assert len(values) == t.w * t.h
    if t.bpp == 4: return bytes(a | b << 4 for a, b in zip(values[::2], values[1::2]))
    return bytes(values) if t.bpp == 8 else struct.pack('<%dH' % len(values), *values)


def rgb(v): return (v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3


def palette(d, t, row=0):
    return [rgb(v) for v in struct.unpack_from('<%dH' % t.ccols, d, t.at + t.clut + row * t.ccols * 2)]


def image(d, t, row=0):
    from PIL import Image
    v = indexes(d, t); im = Image.new('RGB', (t.w, t.h))
    if t.bpp == 16: im.putdata([rgb(x) for x in v]); return im
    p = palette(d, t, row) if t.clut else [(i * 255 >> t.bpp,) * 3 for i in range(1 << t.bpp)]
    p += [(255, 0, 255)] * (256 - len(p)); im.putdata([p[x] for x in v]); return im


if __name__ == '__main__':
    import os, sys, lz
    from archive import Archive
    seen = set(); i, n = map(int, os.environ.get('PART', '0/1').split('/'))
    for disc in sys.argv[1:]:
        a = Archive(disc)
        for k, (l, c) in enumerate(a.files):
            if not 0 < c < 5000 or k % n != i: continue   # larger ones are films and sound
            d = a.data(k); how = 'raw'; ts = list(scan(d))
            if not ts and a.folder(k) == 0:
                try: d = lz.unpack(d)[0]; ts = list(scan(d)); how = 'lz'
                except Exception: continue
            for t in ts:
                h = hash(d[t.at:t.at + t.size])
                if h not in seen: seen.add(h); print(disc, k, a.folder(k), how, hex(t.at), t.bpp, t.w, t.h, t.x, t.y, t.crows)
