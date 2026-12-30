#!/usr/bin/env python3
"""The staff roll: folder 85 = a grey palette and 27 screens of 320 x 240 bytes that scroll by as one strip (31 = black, 0 = white, 1-30 = grey).
translation/credits.txt has one line for every line of the Japanese roll; it is put at the same height.

  credits.py DISC.bin OUT.png     the English roll as one picture, nine screens beside each other"""
import os, sys
from PIL import Image
from film import line
TEXT = os.path.dirname(os.path.abspath(__file__)) + '/../translation/credits.txt'; W, H = 320, 240


def files(a):
    """{file number: new bytes}"""
    K = [k for k, (l, c) in enumerate(a.files) if c and a.folder(k) == 85][1:]; D = [a.data(k) for k in K]; assert len(K) == 27; strip = b''.join(d[:W * H] for d in D); rows = []
    for y in range(len(strip) // W):
        if strip[y * W:y * W + W].strip(b'\x1f'):
            if rows and y - rows[-1][1] == 1: rows[-1][1] = y
            else: rows.append([y, y])
    L = open(TEXT, encoding='utf-8').read().rstrip('\n').split('\n')[1:]; assert len(L) == len(rows), (len(L), len(rows)); new = Image.new('L', (W, H * 27))
    for t, (a0, b0) in zip(L, rows):
        head = t[:2] == '# '
        if t == '.': new.paste(230, (159, a0, 162, a0 + 3)); continue
        size = 12 if head else 15
        while (m := line(t[2:] if head else t, size, 500 if head else 600)).width > 312: size -= 1
        new.paste(255, (24 if head else (W - m.width) // 2, (a0 + b0) // 2 - round(size * .72)), m)
    b = bytes(31 if v < 8 else 0 if v > 250 else min(30, v >> 3) for v in new.tobytes()); return {k: b[i * W * H:(i + 1) * W * H] + d[W * H:] for i, (k, d) in enumerate(zip(K, D))}


if __name__ == '__main__':
    from archive import Archive
    F = list(files(Archive(sys.argv[1])).values()); im = Image.new('L', (W * 9, H * 3))
    for i, d in enumerate(F): im.paste(Image.frombytes('L', (W, H), bytes(255 if v == 0 else 0 if v == 31 else v * 8 for v in d[:W * H])), (i // 3 * W, i % 3 * H))
    im.save(sys.argv[2])
