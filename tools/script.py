#!/usr/bin/env python3
"""Event script bytecode of Yakata. The interpreter is at 8001E740 of the program, its table of 160 commands at 8006C930 (index = command xor 80h);
commands C0-DC live in program part 6, DF-FF in part 7 (tools/lz.py). An expression is a row of terms and operators that ends with 00."""
LEN = {0x85: 3, 0x87: 14, 0x89: 1, 0x8a: 1, 0x8b: 1, 0x8e: 9, 0x8f: 1, 0x90: 4, 0x91: 3, 0x92: 3, 0x93: 2, 0x95: 3, 0x97: 4, 0x98: 1, 0x99: 1, 0x9b: 1, 0x9d: 1,
       0x9e: 2, 0x9f: 3, 0xa1: 2, 0xa2: 1, 0xa3: 2, 0xa5: 4, 0xa6: 1, 0xa7: 2, 0xa8: 2, 0xa9: 1, 0xb0: 6, 0xb1: 3, 0xb2: 3, 0xb3: 6, 0xb4: 8, 0xb6: 3, 0xb7: 1, 0xb8: 1,
       0xb9: 1, 0xba: 1, 0xbc: 6, 0xbd: 4, 0xbe: 4, 0xbf: 5, 0xc1: 8, 0xc2: 8, 0xc3: 13, 0xc4: 6, 0xc5: 2, 0xc9: 1, 0xca: 10, 0xcb: 7, 0xcc: 12, 0xcd: 13, 0xce: 6,
       0xd1: 3, 0xd2: 4, 0xd3: 1, 0xd4: 6, 0xd5: 10, 0xd6: 2, 0xd7: 4, 0xd8: 1, 0xd9: 2, 0xda: 2, 0xdb: 11, 0xdc: 3, 0xdf: 1, 0xe0: 4, 0xe1: 10, 0xe2: 2, 0xe3: 12,
       0xe4: 5, 0xe5: 3, 0xe6: 4, 0xe7: 6, 0xe8: 15, 0xe9: 20, 0xea: 2, 0xeb: 3, 0xec: 6, 0xed: 9, 0xee: 3, 0xef: 10, 0xf0: 8, 0xf1: 4, 0xf3: 10, 0xf4: 1,
       0xf5: 2, 0xf6: 1, 0xf9: 2, 0xfa: 5, 0xfb: 6, 0xfc: 3, 0xfd: 12, 0xfe: 2, 0xff: 2}
TEXT = {0x80: 0, 0x82: 4, 0x84: 0, 0x86: 0, 0x8c: 0, 0x94: 5, 0x9c: 0, 0xf2: 8}  # bytes before a string that ends with 00


class Bad(Exception): pass


class Script:
    """d[a:b] in one straight pass. ops = [(place, command)], jumps = [place of a 16-bit address], texts = [(place, command, length without the 00)]; places count from a."""
    def __init__(s, d, a, b, loose=False):
        """loose: the end is not known; it is the first command A0 (stop) that no jump goes beyond"""
        s.d = d[a:b]; s.ops = []; s.jumps = []; s.texts = []; p = 0
        while p < len(s.d):
            p = s.op(p)
            if loose and s.ops[-1][1] == 0xa0 and p > max((s.d[q] | s.d[q + 1] << 8 for q in s.jumps), default=0): s.d = s.d[:p]; break
        s.starts = {q for q, _ in s.ops} | {len(s.d)}
    def expr(s, p):
        while True:
            t = s.d[p]
            if t == 0: return p + 1
            if t == 0x10: p += 3
            elif 0x11 <= t <= 0x14: p = s.expr(p + 1)  # a game variable: its number is an expression of its own
            elif 0x20 <= t <= 0x30: p += 1
            elif t >= 0x80: p = s.op(p, True)
            else: raise Bad('term %02x at %x' % (t, p))
    def op(s, p, inner=False):
        c = s.d[p]; q = p + 1
        if not inner: s.ops.append((p, c))
        if c in (1, 5): q = s.expr(q); s.jumps.append(q); return q + 2
        if c == 3: return s.expr(q)
        if c in (6, 7): s.jumps.append(q); return q + 2
        if 0x11 <= c <= 0x14:
            q = s.expr(q); k = s.d[q]; q += 1
            return s.expr(q) if k == 0x2f else q
        if c in TEXT:
            q += TEXT[c]; e = s.d.index(0, q); s.texts.append((q, c, e - q)); return e + 1
        if c in (0, 2, 4, 8) or c >= 0x80: return q + LEN.get(c, 0)
        raise Bad('command %02x at %x' % (c, p))
