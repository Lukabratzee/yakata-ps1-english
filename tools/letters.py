"""English in the game's text: one byte a letter, plain ASCII, but for three signs that are commands of the game. The hook (hook.py) draws them with their own widths."""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__)); ROWS = 11
MOVED = {'.': '|', '/': '{', '>': '}'}                    # 2E, 2F and 3E are commands
PLAIN = str.maketrans({'’': "'", '‘': "'", '“': '"', '”': '"', '—': '-', '–': '-', '…': '...', 'é': 'e', 'ō': 'o', 'ū': 'u', '×': 'x'})


def glyphs(path=os.path.join(HERE, '..', 'assets', 'spleen-6x12.bdf')):
    """{letter: (step, 11 rows)}: Spleen 6x12 cut to the real width of each letter"""
    g = {int(m[1]): [int(x, 16) for x in m[2].split()] for m in re.finditer(r'ENCODING (\d+)\n.*?BITMAP\n(.*?)ENDCHAR', open(path).read(), re.S)}; o = {' ': (4, bytes(ROWS))}
    for c in range(33, 127):
        r = g[c][1:]; k = [x for x in range(8) if any(v >> 7 - x & 1 for v in r)]; o[chr(c)] = (k[-1] - k[0] + 2, bytes(v << k[0] & 255 for v in r))
    return o


GLYPHS = glyphs()
width = lambda s: sum(GLYPHS[c][0] for c in s)
encode = lambda s: ''.join(MOVED.get(c, c) for c in s).encode('ascii')


def wrap(s, w):
    """lines of at most w pixels; '/' in the text is a forced new line"""
    o = []
    for part in s.split('/'):
        l = ''
        for x in part.split(' '):
            if l and width(l + ' ' + x) > w: o.append(l); l = x
            else: l = l + ' ' + x if l else x
        o.append(l)
    return o


def font():
    """95 letters of 12 bytes: step, then the rows. The moved signs sit at their new codes"""
    back = {v: k for k, v in MOVED.items()}
    return b''.join(bytes([GLYPHS[c][0]]) + GLYPHS[c][1] for c in (back.get(chr(k), chr(k)) for k in range(32, 127)))
