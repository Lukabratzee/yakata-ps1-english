#!/usr/bin/env python3
"""Functions of the program that nothing in it mentions (jump, branch, word or lui pair): room for new code.   unused.py EXE [MIN]"""
import struct, sys


def unused(d, least=256, base=0x80010000):
    d = d[0x800:]; W = struct.unpack('<%dI' % (len(d) // 4), d[:len(d) // 4 * 4]); end = base + len(d); ref = {}
    add = lambda t, k: base <= t < end and ref.setdefault(t & ~3, []).append(k)
    hi = {}
    for k, w in enumerate(W):
        op = w >> 26; s = (((w & 0xffff) ^ 0x8000) - 0x8000); pc = base + 4 * k
        if op in (2, 3): add(0x80000000 | (w & 0x3ffffff) << 2, k)
        elif op in (1, 4, 5, 6, 7): add(pc + 4 + s * 4, k)
        elif op == 15: hi[w >> 16 & 31] = (w & 0xffff) << 16, k
        elif op in (9, 13) or 32 <= op < 48:
            r = w >> 21 & 31
            if r in hi and k - hi[r][1] < 40: add(hi[r][0] + ((w & 0xffff) if op == 13 else s), k)
        add(w, k)
    starts = [0] + [k + 2 for k in range(len(W)) if W[k] == 0x03e00008]; out = []; run = None
    for a, e in zip(starts, starts[1:]):
        free = any(W[a:e]) and not any(any(not a <= s < e for s in ref.get(base + 4 * k, ())) for k in range(a, e))
        if free: run = [run[0], e] if run and run[1] == a else [a, e]
        if (not free or e == starts[-1]) and run:
            if (run[1] - run[0]) * 4 >= least: out.append((base + 4 * run[0], base + 4 * run[1]))
            run = None
    return out


if __name__ == '__main__':
    r = unused(open(sys.argv[1], 'rb').read(), int(sys.argv[2]) if len(sys.argv) > 2 else 256)
    for a, e in r: print(hex(a), hex(e), e - a)
    print(sum(e - a for a, e in r), 'bytes')
