"""The house plans of the Map screen (folder 12): titles and room labels in English, from translation/plans.txt.

    python tools/plans.py DISC.bin OUT.png     self-check, and a sheet of all plans with their labels and leader lines

A plan file: pointers to the drawing (TIM), the label layer (TIM of the same size), the walls of the rooms, and
a block with the title (24 bytes) and 18 records x y w h x1 y1 x2 y2 (halfwords). The game wipes the box x y w h of
the label layer when the room has not been visited, and else draws a leader line from x1,y1 to x2,y2 (the room)."""
import os, struct, sys
import letters, tim
from pictures import Pic

LIST = os.path.join(letters.HERE, '..', 'translation', 'plans.txt'); INK, SHADE = (144, 144, 136), (40, 32, 32)
lines = lambda: [l.rstrip('\n').split('|') for l in open(LIST) if l[0] != '#']


def place(boxes, texts, W, H):
    """new x y w h x1 y1 for each label: near the old place, inside the plan, clear of the others, the line on the same side"""
    o = []
    for (x, y, w, h, x1, y1, *_), t in zip(boxes, texts):
        n = letters.width(t) + 4 & ~3
        if not t: o.append((x, y, w, h, x1, y1)); continue
        side = -1 if x1 < x else x1 >= x + w; want = {-1: x, 1: x + w - n, 0: x + (w - n) // 2}[int(side)]
        def cost(p): return abs(p[0] - want) + 2 * abs(p[1] - y)
        free = [(X, Y) for Y in range(max(4, y - 24), min(H - 16, y + 24) + 1, 2) for X in range(8, W - 8 - n + 1, 4)
                if not any(X < a + c + 8 and a < X + n + 8 and Y < b + d and b < Y + h for a, b, c, d, *_ in o)
                and not any(X < a + c and a < X + n and Y < b + d and b < Y + h for a, b, c, d in (q[:4] for q in boxes[len(o) + 1:]) if c)]
        X, Y = min(free, key=cost)
        o.append((X, Y, n, h, {-1: X - 1, 1: X + n, 0: min(max(x1, X), X + n - 1)}[int(side)] if x1 or y1 else 0, y1 + Y - y if x1 or y1 else 0))
    return o


def files(a):
    o = {}
    for k, (title, *names) in enumerate(lines()):
        i = a.folders[12] + k; d = bytearray(a.data(i)); at = struct.unpack_from('<5I', d)[4]
        assert len(title) < 24 and letters.width(title) <= 120, title
        d[at:at + 24] = letters.encode(title).ljust(24, b'\0')
        R = [struct.unpack_from('<8h', d, at + 24 + 16 * j) for j in range(18)]; R = [r for r in R if r[2]]; assert len(R) == len(names), (title, len(R))
        if names:
            p = Pic(d, list(tim.scan(bytes(d)))[1]); p.fill((0, 0) + p.im.size)
            for j, (r, n, t) in enumerate(zip(R, place(R, names, *p.im.size), names)):
                struct.pack_into('<6h', d, at + 24 + 16 * j, *n); p.pixels(n[0], n[1], t, INK, SHADE)
            p.save()
        o[i] = bytes(d)
    return o


if __name__ == '__main__':
    from archive import Archive
    from PIL import Image, ImageDraw
    a = Archive(sys.argv[1]); m = Image.new('RGB', (5 * 500, 4 * 484)); n = 0
    for i, d in files(a).items():
        T = list(tim.scan(d)); im = tim.image(d, T[0]).point(lambda v: v // 2 + 40); t = tim.image(d, T[1]); at = struct.unpack_from('<5I', d)[4]; ink = 0
        im.paste((255, 255, 255), (0, 0), t.convert('L').point(lambda v: 255 if v > 100 else 0)); D = ImageDraw.Draw(im); B = []
        for j in range(18):
            x, y, w, h, x1, y1, x2, y2 = struct.unpack_from('<8h', d, at + 24 + 16 * j); B.append((x, y, x + w, y + h))
            if x1: D.line((x1, y1, x2, y2), (255, 120, 80))
        for x, y, X, Y in B: t.paste((0, 0, 0), (x, y, X, Y))
        assert t.getbbox() is None, (i, 'ink outside the boxes')
        D.text((6, 2), d[at:at + 24].decode('ascii').strip('\0'), (255, 255, 0)); k = i - a.folders[12]; m.paste(im, (k % 5 * 500, k // 5 * 484)); n += 1
    m.save(sys.argv[2]); print(n, 'plans ok')
