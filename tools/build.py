#!/usr/bin/env python3
"""build.py DISC1.bin DISC2.bin DISC3.bin OUTDIR [1 2 3]       the English discs (or only the numbered ones) and their .cue files"""
import glob, os, re, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import credits, film, hook, letters, pictures, plans, tables, text
from archive import Archive
from discio import Disc
EXE, BASE = 40, 0x80018000                                  # sector and address of the program
SPARE = {1: 269418, 2: 228274, 3: 284881}; SPARE_LEN = 13500     # XXXXXXXX. : 27 MB of zeros on every disc
BOX, WIDE = 198, 250; NAME = 48                             # pixels of a line: talk, big pages; room kept for a name that the game fills in
STEP = {ord(letters.MOVED.get(c, c)): g[0] for c, g in letters.GLYPHS.items()}
CODE = re.compile(r'<([0-9a-f]+)>')


def translation():
    """{(group, number): English}"""
    o = {}
    for p in glob.glob(ROOT + '/translation/[0-9][0-9].txt'):
        for m in re.finditer(r'(?m)^(\d+) (.+)$', open(p, encoding='utf-8').read()): assert (k := (os.path.basename(p)[:2], int(m[1]))) not in o, k; o[k] = m[2]
    return o


def measure(s): return letters.width(CODE.sub('', s)) + sum(NAME if m[1][:2] == '0c' else 6 if m[1][:2] == '16' else 0 for m in CODE.finditer(s))


def blank(s): return re.sub(r'\[(.*?)\]', lambda m: ' ' * round(measure(m[1]) / measure(' ')), s)     # [text] = as much room as the text would take


def wrap(s, w):
    o = []; s = blank(s)
    for part in s.split('/'):
        if part[0:1] == '^': o.append(' ' * round((BOX - measure(part[1:])) / 2 / measure(' ')) + part[1:]); continue      # a title in the middle
        l = None
        for x in part.split(' '):
            if l is not None and measure(l + ' ' + x) > w: o.append(l); l = x
            else: l = x if l is None else l + ' ' + x
        o.append(l)
    return o


def raw(s):
    o = b''; p = 0
    for m in CODE.finditer(s): o += letters.encode(s[p:m.start()]) + bytes.fromhex(m[1]); p = m.end()
    return o + letters.encode(s[p:])


def lay(s, cmd, where=''):
    """English -> [bytes], one for every page"""
    s = s.translate(letters.PLAIN); pages = []
    for page in s.split('||'):
        if cmd in (0x80, 0x82): L = wrap(page, BOX); most, w = 4, BOX
        elif cmd in (0x8c, 0x94): L = wrap(page, WIDE); most, w = (9 if cmd == 0x8c else 4), WIDE
        elif cmd == 0x84: q, _, a = page.partition('<15>'); L = wrap(q, BOX); L = L[:-1] + (L[-1] + '<15>' + a).split('/') if a else L; most, w = 99, WIDE; assert len(wrap(q, BOX)) <= 4, where
        elif cmd == 0xf2: L = wrap(page, BOX); most, w = 3, BOX
        else: L = page.split('/'); most, w = 99, WIDE
        if len(L) > most or max(measure(y) for x in L for y in x.split('<15>')) > w: raise ValueError('%s does not fit: %s' % (where, L))
        pages.append(b'\r'.join(map(raw, L)))
    return pages


def caption(jp, e, x):
    """left edge of a caption: the middle stays where it was; one that begins with a space keeps its left edge"""
    L = e.split(b'\r'); w = max(sum(STEP[c] for c in l) for l in L); old = max(len(l) for l in jp.split(b'\r')) * 6
    if e[:1] != b' ': x = max(8, min(x + old // 2 - w // 2, 312 - w))
    if x + w > 314 or len(L) > jp.count(b'\r') + 1: print('   caption', x, w, len(L), e)
    return x


def encode_script(s, E):
    """a decoded script with its texts replaced -> bytes; jumps follow"""
    out = bytearray(); new = {}; T = {}
    for q, c, l in s.texts: T.setdefault(q, (c, l))
    J = set(s.jumps); at = []; ops = sorted(p for p, _ in s.ops); p = 0; marks = sorted(set(ops) | {len(s.d)}); k = 0
    cuts = sorted([(q, 'T') for q in T] + [(q, 'J') for q in J]); ci = 0
    for a, b in zip(marks, marks[1:]):
        new[a] = len(out); p = a
        while ci < len(cuts) and cuts[ci][0] < b:
            q, kind = cuts[ci]; ci += 1; out += s.d[p:q]
            if kind == 'J': at.append((len(out), struct.unpack_from('<H', s.d, q)[0])); out += b'\0\0'; p = q + 2
            else:
                c, l = T[q]; e = E(s.d[q:q + l], c) if l else None
                if e is None: p = q; continue
                assert len(e) == 1 or c == 0x80
                if c == 0x94: struct.pack_into('<H', out, len(out) - 5, caption(s.d[q:q + l], e[0], struct.unpack_from('<H', s.d, q - 5)[0]))
                for x in e[:-1]: out += x + b'\0\x80'
                out += e[-1]; p = q + l
        out += s.d[p:b]
    new[len(s.d)] = len(out)
    for q, t in at: struct.pack_into('<H', out, q, new[t])
    assert len(out) < 65536
    return bytes(out)


def rebuild(d, parts):
    """a file whose first word tells which words are places in it; parts = {(from, to): new bytes}"""
    n, m = struct.unpack_from('<2H', d); w = []; p = 4
    for k in range(n): w.append(p); p += 8 if k < m else 4
    o = bytearray(d); P = {q: struct.unpack_from('<I', d, q)[0] for q in w}
    for (a, b), x in sorted(parts.items(), reverse=True):
        room = b - a; diff = max(0, len(x) - room); diff += -diff % 4; x += bytes(room + diff - len(x)); o[a:b] = x
        for q in P:
            if P[q] >= b: P[q] += diff
    for q, v in P.items(): struct.pack_into('<I', o, q, v)
    end = max(P.values()); used = len(d.rstrip(b'\0')) + len(o) - len(d); return bytes(o[:max(used, end)])


def build(n, A, ids, V, out):
    a = A[n - 1]; path = '%s/yakata-en-disc%d.bin' % (out, n); shutil.copyfile(sys.argv[n], path); D = Disc(path); left = set(); used = 0; cache = {}; bad = []

    def program(at, b): D.write(EXE, at - BASE + 0x800, b)
    parts = []; hook.install(program, lambda *x: parts.append(x))

    def store(i, x, where=None):
        """file i = x: in its old place, or among the spare sectors when it has grown; gives the place there"""
        nonlocal used
        l, k = a.files[i]; need = -(-len(x) // 2048)
        if need <= k: D.write(l, 0, x + bytes(k * 2048 - len(x))); return None
        if where is None: where = SPARE[n] + used; used += need; assert used <= SPARE_LEN; D.write(where, 0, x + bytes(need * 2048 - len(x)))
        q = where + 150; bcd = lambda v: v // 10 << 4 | v % 10
        D.write(23, i * 8, struct.pack('<BBBBI', bcd(q // 4500), bcd(q // 75 % 60), bcd(q % 75), 0, need)); return where
    for i, x in {**pictures.files(a), **plans.files(a), **credits.files(a), **tables.files(a), **tables.program(a, program, parts)}.items(): store(i, x)

    for s, b in film.patch(A, n, sys.argv[n]): D.write(s, 0, b)

    def E(b, c):
        k = ids.get(b)
        if c == 0x86 or k is None: return None
        if k not in V: left.add(k); return None
        try: return lay(V[k], c, k)
        except (ValueError, KeyError, UnicodeEncodeError) as e: bad.append(repr(e)); return None
    for f, i, d, p, ss in text.walk(a):
        if d not in cache:
            new = {q: encode_script(s, E) for q, s in zip(p, ss)}
            if f in text.RAW: x = new[p[0]]
            elif all(x == d[a0:b0] for (a0, b0), x in new.items()): x = None
            else: x = rebuild(d, new)
            cache[d] = [x, None]
        x, where = cache[d]
        if x is None: continue
        cache[d][1] = store(i, x, where)
    s = D.finish(); open(path[:-3] + 'cue', 'w').write('FILE "%s" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n' % os.path.basename(path))
    print('disc', n, 'sectors changed', s, 'spare used', used, 'of', SPARE_LEN, 'not translated', len(left), 'problems', len(set(bad)))
    for b in sorted(set(bad))[:40]: print('  ', b)


if __name__ == '__main__':
    A = [Archive(p) for p in sys.argv[1:4]]; ids, _ = text.collect(A); V = translation(); os.makedirs(sys.argv[4], exist_ok=True); known = set(ids.values()); assert not (x := [k for k in V if k not in known]), x[:5]
    for n in [int(x) for x in sys.argv[5:]] or (1, 2, 3): build(n, A, ids, V, sys.argv[4])
