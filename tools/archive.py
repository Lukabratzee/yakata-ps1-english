#!/usr/bin/env python3
"""The archive of Yakata: CDRTBL.DAT lists every file as BCD minute/second/frame + number of sectors, FDTBL.DAT gives the first file of each folder.

  archive.py DISC.bin      lists folder, file, sector, sectors, first bytes"""
import struct, sys
SEC = 2352
bcd = lambda b: (b >> 4) * 10 + (b & 15)


class Archive:
    def __init__(s, path):
        s.raw = open(path, 'rb').read(); t = s.read(23, 15); f = struct.unpack('<1024H', s.read(38, 1)); s.files = []
        s.folders = []
        for x in f:
            if s.folders and x < s.folders[-1]: break
            s.folders.append(x)
        for i in range(0, len(t), 8):
            m, c, r, _, n = struct.unpack('<BBBBI', t[i:i + 8]); s.files.append(((bcd(m) * 60 + bcd(c)) * 75 + bcd(r) - 150 if n else 0, n))
    def read(s, lba, n): return b''.join(s.raw[k * SEC + 24:k * SEC + 2072] for k in range(lba, lba + n))
    def data(s, i): return s.read(*s.files[i])
    def folder(s, i): return max((k for k, x in enumerate(s.folders) if x <= i), default=-1)


if __name__ == '__main__':
    a = Archive(sys.argv[1])
    for i, (l, n) in enumerate(a.files):
        if n: print(a.folder(i), i, l, n, a.read(l, 1)[:24].hex(' '))
