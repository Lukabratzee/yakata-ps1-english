#!/usr/bin/env python3
"""The packing of Yakata's program parts (folder 0, files 4-11): u32 size, then LZSS: flag byte (lowest bit first, 1 = plain byte), else length-2 in 4 bits and a 12-bit place in a 4096-byte ring that starts at 1."""
import struct


def unpack(d):
    n = struct.unpack_from('<I', d)[0]; ring = bytearray(4096); w = 1; o = bytearray(); p = 4
    while len(o) < n:
        f = d[p]; p += 1
        for k in range(8):
            if len(o) >= n: break
            if f >> k & 1: c = [d[p]]; p += 1; o += bytes(c); ring[w] = c[0]; w = w + 1 & 4095
            else:
                q = (d[p] & 15) << 8 | d[p + 1]; l = (d[p] >> 4) + 2; p += 2
                for j in range(l): b = ring[q + j & 4095]; ring[w] = b; w = w + 1 & 4095; o.append(b)
    return bytes(o[:n]), p


def pack(d):
    """Greedy, three-byte index; the ring place 0 is never used as a start (it may be an end mark)."""
    o = bytearray(struct.pack('<I', len(d))); i = 0; at = {}; add = lambda k: at.setdefault(d[k:k + 2], []).append(k)
    while i < len(d):
        fp = len(o); o.append(0)
        for k in range(8):
            if i >= len(d): break
            best = (0, 0)
            for j in reversed(at.get(d[i:i + 2], [])[-400:]):
                if i - j > 4078: break
                if (j + 1) & 4095 == 0: continue
                l = 2
                while l < 17 and i + l < len(d) and d[j + l] == d[i + l]: l += 1
                if l > best[0]: best = (l, j)
                if l == 17: break
            l, j = best
            if l >= 2: q = j + 1 & 4095; o += bytes([(l - 2) << 4 | q >> 8, q & 255])
            else: l = 1; o[fp] |= 1 << k; o.append(d[i])
            for z in range(l): add(i + z)
            i += l
    return bytes(o)


if __name__ == '__main__':
    import sys; from archive import Archive
    a = Archive(sys.argv[1])
    for i in range(4, 12):
        d = a.data(i); u, p = unpack(d); q = pack(u); assert unpack(q)[0] == u; print(i, len(d), p, len(u), len(q), u[:4].hex()); open('%s/ov%d.bin' % (sys.argv[2], i), 'wb').write(u)
