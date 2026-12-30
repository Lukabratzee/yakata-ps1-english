#!/usr/bin/env python3
"""All text of the event scripts, numbered: every different string once, in the order of the discs. Group = folder of the first file that has it.

  text.py DISC1.bin DISC2.bin DISC3.bin OUTDIR     writes the Japanese as OUTDIR/<group>.txt (speaker number, command, text)"""
import os, re, struct, sys
from archive import Archive
from script import Script, Bad

RAW = {15}; MAPS = {21}; SCENES = range(22, 79)          # folders: tips and lessons / outdoor maps / everything indoors
u32 = lambda d, p: struct.unpack_from('<I', d, p)[0]


def places(folder, d):
    """[(from, to)] of the scripts in a file"""
    if folder in RAW: return [(0, len(d))] if d.strip(b'\0') else []
    if folder in MAPS and d[2:4] == b'\x09\0':
        s = [u32(d, u32(d, 4 + 8 * k)) for k in range(5)]; return [(s[2], s[3]), (s[3], s[4])]
    if folder in SCENES and d[:8] == b'\x07\0\0\0\x20\0\0\0':
        h = struct.unpack_from('<8I', d); return [(h[1], h[2]), (h[2], h[3]), (h[3], h[4] or h[6] or h[3] + 2)]
    return []


def walk(a):
    """(folder, file, data, [Script]) of every file with scripts"""
    for i, (l, n) in enumerate(a.files):
        f = a.folder(i)
        if not 0 < n < 65536 or f not in RAW and f not in MAPS and f not in SCENES: continue
        d = a.data(i); p = places(f, d)
        if p: yield f, i, d, p, [Script(d, *q, f in RAW) for q in p]


def speaker(s):
    """{place of a text: number after the last command 85 before it}"""
    who = None; o = {}; t = {p for p, _, _ in s.texts}; tp = sorted(t); k = 0
    for q, c in s.ops:
        while k < len(tp) and tp[k] < q: o[tp[k]] = who; k += 1
        if c == 0x85: who = struct.unpack_from('<h', s.d, q + 1)[0]
    for p in tp[k:]: o[p] = who
    return o


def collect(discs):
    """{Japanese bytes: (group, number)}, [(group, number, speaker, command, bytes, disc, file)]"""
    ids = {}; rows = []; count = {}; seen = set()
    for n, a in enumerate(discs, 1):
        for f, i, d, p, ss in walk(a):
            if d in seen: continue
            seen.add(d)
            for s in ss:
                who = speaker(s)
                for q, c, l in s.texts:
                    b = s.d[q:q + l]
                    if c == 0x86 or not b or b in ids: continue
                    g = '%02d' % f; k = count[g] = count.get(g, 0) + 1; ids[b] = (g, k); rows.append((g, k, who[q], c, b, n, i))
    return ids, rows


PARAM = {0x0c: 'name', 0x16: 'colour', 0x17: 'pause', 0x3e: '?'}          # commands inside a text that take one byte


def show(b):
    """bytes -> readable: '/' = new line, <0c01> <1703> = command and its byte, <15> = the answers begin"""
    o = ''; p = 0
    while p < len(b):
        c = b[p]
        if c in PARAM: o += '<%02x%02x>' % (c, b[p + 1]); p += 2
        elif c == 13: o += '/'; p += 1
        elif c < 0x20: o += '<%02x>' % c; p += 1
        elif c < 0x81 or 0xa0 <= c < 0xe0: o += chr(c); p += 1
        else: o += b[p:p + 2].decode('cp932', 'backslashreplace'); p += 2
    return o


if __name__ == '__main__':
    ids, rows = collect([Archive(x) for x in sys.argv[1:4]]); out = sys.argv[4]; os.makedirs(out, exist_ok=True); F = {}; last = None
    for g, k, w, c, b, n, i in rows:
        l = F.setdefault(g, [])
        if (n, i) != last: l.append('# disc %d file %d' % (n, i)); last = (n, i)
        l.append('%d|%s%s|%s' % (k, '' if w is None else w, '' if c == 0x80 else ' %02X' % c, show(b)))
    for g, l in F.items(): open('%s/%s.txt' % (out, g), 'w').write('\n'.join(l) + '\n')
    print(len(rows), 'strings', sum(len(r[4]) for r in rows) // 2, 'characters', {g: sum(len(r[4]) for r in rows if r[0] == g) // 2 for g in F})
