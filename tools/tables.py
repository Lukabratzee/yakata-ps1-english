"""Everything that is not in the event scripts: items, magic, monsters, Miruko's memos, names, menus and messages of the program (translation/*.txt with names, not numbers)."""
import os, re, struct
import letters, lz
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'translation')
# folder 13: files 1 items, 2 magic, 3 results of fusion, 4 memos. Folder 17: a file for every group of monsters. Folder 18 file 0: all monsters, again in 84 for the monster book
PEOPLE = 0x8006cc84                                  # 64 names of 12 bytes
PART0 = 0x80095a18                                   # every packed part is unpacked to this place; file number = part number
# An item has two name fields of 18 bytes that hold the same. All readers of the second one (+32h) are sent to the first, which may then use both: 35 letters
SECOND = [0x8003016c, 0x80032378, 0x80032380, 0x8003d254, 0x8003dc98, 0x8003e204, 0x80047f28, 0x800480f0, 0x80048364, 0x8004838c, 0x800483d8, 0x800484e4, 0x80048630, 0x80048660, 0x80048774, 0x8004a5cc]; SECOND8 = [0x800d2798]
CHAPTER = [0x8009b9cc, 0x8009b9d0]                     # part 5 looks for the number of the chapter in the 2nd letter of a save's title (to show its disc); in English it is the 1st. 11 letters, then the game writes the time
string = lambda b: bytes(b).split(b'\0')[0]
numbered = lambda name: {int(k): v for k, v in re.findall(r'(?m)^(\d+) (.*)$', open('%s/%s.txt' % (ROOT, name), encoding='utf-8').read())}


def code(s, lines=True):
    """English of a table -> bytes. '/' = new line (2F), {n} = column n, <0c01> = commands; wide letters stay Shift-JIS"""
    o = b''
    for t in re.split(r'(<(?:[0-9a-f]{2})+>|\{\d+\}|/)', s):
        if re.fullmatch(r'<(?:[0-9a-f]{2})+>', t): o += bytes.fromhex(t[1:-1])
        elif re.fullmatch(r'\{\d+\}', t): o += bytes([0x7f, 0x80 + int(t[1:-1])])
        elif t == '/' and lines: o += b'/'
        else: o += ''.join(letters.MOVED.get(c, c) for c in t).encode('cp932')
    return o


def put(d, at, room, s):
    """string into a field of `room` bytes, the rest zero"""
    b = code(s); assert len(b) < room, (hex(at), room, s); d[at:at + room] = b + bytes(room - len(b))


def memo_lines(d):
    for m in re.finditer(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e]){2,}', d):
        try: t = m[0].decode('cp932')
        except UnicodeDecodeError: continue
        if re.search('[ぁ-んァ-ン一-龥]', t): yield m.start(), len(m[0])


def files(a):
    """{file number: new bytes} for the tables of a disc"""
    I = {k: v.split('|') for k, v in numbered('items').items()}; M = numbered('monsters'); o = {}; ITEMS, MAGIC, FUSION, MEMOS = (a.folders[13] + k for k in (1, 2, 3, 4)); MONSTERS = a.folders[18]
    d = bytearray(a.data(ITEMS)); byname = {}
    for k, (n, t) in I.items():
        q = k * 128; byname.setdefault(string(d[q + 0x20:q + 0x32]), (n, t)); put(d, q + 0x20, 0x24, n); put(d, q + 0x44, 0x3c, t)
    o[ITEMS] = d
    g = a.data(MAGIC); spell = {k: v.split('|') for k, v in numbered('magic').items()}
    for k, (n, t) in spell.items(): q = k * 0x7c; byname.setdefault(string(g[q + 0x14:q + 0x2c]), (n, t)); byname[string(g[q + 0x14:q + 0x2c]), string(g[q + 0x2c:q + 0x4c])] = n, t
    d = bytearray(a.data(FUSION))
    for q in range(0, len(d) - 255, 256):
        for x in (0x1c, 0x98):
            b = string(d[q + x:q + x + 0x18]); c = b, string(d[q + x + 0x18:q + x + 0x54])
            if b: n, t = byname.get(c) or byname[b]; put(d, q + x, 0x18, n); put(d, q + x + 0x18, 0x3c if x == 0x1c else 0x18, t if x == 0x1c else n)
    o[FUSION] = d
    d = bytearray(a.data(MAGIC))
    for k, (n, t) in spell.items(): put(d, k * 0x7c + 0x14, 0x18, n); put(d, k * 0x7c + 0x2c, 0x20, t)
    o[MAGIC] = d
    d = bytearray(a.data(MEMOS)); L = list(memo_lines(d)); E = numbered('memos'); assert len(L) == len(E)
    for k, (q, n) in enumerate(L): b = code(E[k], False); room = 44 - (q - (0x284 if q < 0x1700 else 0x173c)) % 44; assert len(b) < room, E[k]; d[q:q + room] = b + bytes(room - len(b))
    o[MEMOS] = d
    d = bytearray(a.data(MONSTERS)); who = {}
    for k, v in M.items(): q = k * 0x7c + 0x1c; who[string(d[q:q + 0x20])] = v; put(d, q, 0x20, v)
    assert a.data(MONSTERS) == a.data(a.folders[84]); o[MONSTERS] = o[a.folders[84]] = d
    for i, (l, n) in enumerate(a.files):
        if a.folder(i) != 17 or not 0 < n < 100: continue
        d = bytearray(a.data(i)); old = bytes(d)
        for q in range(0, 0x7c * 8, 0x7c):
            b = string(d[q + 0x1c:q + 0x3c])
            if b in who: put(d, q + 0x1c, 0x20, who[b])
        if d != old: o[i] = d
    return {i: bytes(d) for i, d in o.items()}


def program(a, write, patches=()):
    """write(address, bytes) into the program; patches = [(part, address, bytes)]; returns {file: new packed part}"""
    part = 0; P = {}; exe = a.read(40, 253)[0x800:]
    for k, v in numbered('people').items(): b = code(v); assert len(b) < 12, v; write(PEOPLE + 12 * k, b + bytes(12 - len(b)))
    for l in open(ROOT + '/program.txt', encoding='utf-8'):
        l = l.rstrip('\n')
        if l[:1] == '=': part = int(l[1:]); P[part] = bytearray(lz.unpack(a.data(part))[0]) if part else None; continue
        if not l or l[0] == '#': continue
        at, s = l.split(' ', 1); at = int(at, 16); d, base = (P[part], PART0) if part else (exe, 0x80018000); q = at - base; e = d.index(0, q); assert e > q and b'\n' not in d[q:e] and bytes(d[q:e]).decode('cp932'), l   # a string and not a table of addresses
        room = e - q + 1                             # with its 00 and the filling up to the next word
        while (at + room) % 4 and d[q + room] == 0: room += 1
        b = code(s); 
        if len(b) >= room: print('   too long by', len(b) - room + 1, l)
        b = b[:room - 1]; b += bytes(room - len(b))
        if part: d[q:q + len(b)] = b
        else: write(at, b)
    for at in SECOND: assert exe[at - 0x80018000] == 0x32, hex(at); write(at, b'\x20')
    for at in SECOND8: assert P[8][at - PART0] == 0x32, hex(at); P[8][at - PART0] = 0x20
    for k, at in enumerate(CHAPTER): assert P[5][at - PART0] == 2 + k; P[5][at - PART0] = k
    for k, at, b in patches: P[k][at - PART0:at - PART0 + len(b)] = b
    return {k: lz.pack(bytes(v)) for k, v in P.items() if v is not None}
