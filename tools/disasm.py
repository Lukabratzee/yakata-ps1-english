#!/usr/bin/env python3
"""disasm.py RAM.bin FROM-TO...   MIPS code out of a memory dump, with resolved addresses and strings. r:ADDR lists who mentions an address."""
import re, struct, sys
from capstone import *
r = open(sys.argv[1], 'rb').read(); md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN); md.skipdata = True


def text(v):
    s = r[v & 0x1fffff:][:40].split(b'\0')[0]
    try: t = s.decode('cp932')
    except UnicodeDecodeError: return ''
    return repr(t) if len(t) > 2 and t.isprintable() else ''


def code(a, b):
    hi = {}
    for i in md.disasm(r[a & 0x1fffff:b & 0x1fffff], a):
        if i.mnemonic == 'nop': continue
        o = i.op_str.replace('$', ''); p = o.split(', '); v = None
        if i.mnemonic == 'lui': hi[p[0]] = int(p[1], 16) << 16
        else:
            m = re.match(r'(-?\w+)\((\w+)\)', p[-1])
            if i.mnemonic in ('addiu', 'ori') and p[1] in hi: v = hi[p[1]] + int(p[2], 0)
            elif m and m[2] in hi: v = hi[m[2]] + int(m[1], 0)
            if v is not None and i.mnemonic == 'addiu' and p[0] == p[1]: hi[p[0]] = v
        yield i.address, i.mnemonic, o, v


if __name__ == '__main__':
    for x in sys.argv[2:]:
        if x.startswith('r:'):
            t = int(x[2:], 16); print('--- mentions of', hex(t))
            W = struct.unpack('<%dI' % (len(r) // 4), r); hi = {}
            for k, w in enumerate(W):
                a = 0x80000000 + 4 * k; op = w >> 26
                if w == t: print(hex(a), 'word')
                if op in (2, 3) and (w & 0x3ffffff) << 2 == t & 0xfffffff: print(hex(a), 'jal' if op == 3 else 'j')
                if op == 15: hi[w >> 16 & 31] = (k, w & 0xffff)
                elif op in (9, 13, 32, 33, 35, 36, 37, 40, 41, 43) and (h := hi.get(w >> 21 & 31)) and k - h[0] < 24:
                    lo = w & 0xffff; lo -= 65536 if lo > 32767 and op != 13 else 0
                    if (h[1] << 16) + lo == t: print(hex(a), md.disasm(struct.pack('<I', w), a).__next__().mnemonic)
            continue
        a, b = (int(y, 16) | 0x80000000 for y in x.split('-')); print('---', x)
        for ad, m, o, v in code(a, b): print('%05x %-6s %s%s' % (ad & 0xfffff | ad & 0x100000, m, o, '   ; %x %s' % (v, text(v)) if v else ''))
