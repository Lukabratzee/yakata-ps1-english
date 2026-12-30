#!/usr/bin/env python3
"""English in the films (folder 83): subtitles, the chapter titles, and the text that scrolls through the opening. The codec part is taken over from kindaichi3-ps1.

The films are normal PS1 movies: 320 x 240, 15 frames a second, 2352-byte sectors, 7 of 8 for the picture, 8-9 sectors a frame, coding "version 2".
Only the 16x16 blocks that change are coded again; the rest of a picture is kept as codes and only quantised a little coarser when the
frame would not fit its sectors any more. Nothing moves on the disc and the sound is untouched. A film is called DISC_FILE, e.g. 1_3028.

  film.py DISC.bin 1                     self-check of disc 1: take every 97th frame apart and rebuild it bit for bit
  film.py DISC.bin 1_3028 OUT.png N ...  look at the new frames N (from 0) of a film"""
import concurrent.futures, functools, hashlib, math, os, pickle, re, struct, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from archive import Archive

W, H0, SEC, DATA, FPS = 320, 240, 2352, 2016, 15
HERE = os.path.dirname(os.path.abspath(__file__)); FONT = HERE + '/../assets/RobotoCondensed.ttf'; SERIF = HERE + '/../assets/LibreBaskerville.ttf'; SUBS = HERE + '/../translation/films.tsv'; KEPT = HERE + '/../work/films/'

ZIGZAG = sorted(range(64), key=lambda i: (i // 8 + i % 8, i // 8 if (i // 8 + i % 8) % 2 else i % 8))
QUANT = (2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38, 22, 22, 26, 27, 29, 34, 37, 40,
         22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58, 26, 27, 29, 34, 38, 46, 56, 69, 27, 29, 35, 38, 46, 56, 69, 83)
CODES = {(0, 1): '11', (1, 1): '011', (0, 2): '0100', (2, 1): '0101', (0, 3): '00101', (4, 1): '00110', (3, 1): '00111'}    # MPEG-1 table B.14
for _head, _n, _list in (('0001', 2, '7,1 6,1 1,2 5,1'), ('00001', 2, '2,2 9,1 0,4 8,1'), ('00100', 3, '13,1 0,6 12,1 11,1 3,2 1,3 0,5 10,1'),
        ('0000001', 3, '16,1 5,2 0,7 2,3 1,4 15,1 14,1 4,2'),
        ('00000001', 4, '0,11 8,2 4,3 0,10 2,4 7,2 21,1 20,1 0,9 19,1 18,1 1,5 3,3 0,8 6,2 17,1'),
        ('000000001', 4, '10,2 9,2 5,3 3,4 2,5 1,7 1,6 0,15 0,14 0,13 0,12 26,1 25,1 24,1 23,1 22,1'),
        ('0000000001', 4, ' '.join('0,%d' % n for n in range(31, 15, -1))),
        ('00000000001', 4, ' '.join(['0,%d' % n for n in range(40, 31, -1)] + ['1,%d' % n for n in range(14, 7, -1)])),
        ('000000000001', 4, '1,18 1,17 1,16 1,15 6,3 16,2 15,2 14,2 13,2 12,2 11,2 31,1 30,1 29,1 28,1 27,1')):
    for _i, _p in enumerate(_list.split()): CODES[tuple(map(int, _p.split(',')))] = _head + format(_i, '0%db' % _n)
READ = {v: k for k, v in CODES.items()}
COS = [[round((math.sqrt(.125) if u == 0 else .5) * math.cos((2 * x + 1) * u * math.pi / 16), 9) for x in range(8)] for u in range(8)]      # rounded: the same bytes on every computer
CODE = '(?:' + '|'.join(sorted((v + '[01]' for v in CODES.values()), key=len)) + '|000001[01]{16})'; ONE = re.compile(CODE); AC = re.compile('((?:%s)*)10' % CODE)
CHROMA = ('00', '01', '10', '110', '1110', '11110', '111110', '1111110', '11111110'); LUMA = ('100', '00', '01', '101', '110', '1110', '11110', '111110', '1111110')
SIZE = [{c: n for n, c in enumerate(t)} for t in (CHROMA, LUMA)]; HEAD = [re.compile('|'.join(sorted(t, key=len))) for t in (CHROMA, LUMA)]
# block order: columns of 16x16 blocks from the left, each from the top; Cr, Cb, then four times Y


def split(data, H):
    """frame data -> (q, version, [[DC, AC codes]])"""
    n, magic, q, version = struct.unpack_from('<4H', data); assert magic == 0x3800 and version in (2, 3)
    x = bytearray(data[8:]); x[::2], x[1::2] = x[1::2], x[::2]; bits = format(int.from_bytes(x, 'big'), '0%db' % (8 * len(x))); at = 0; out = []; last = [0, 0, 0]
    for i in range(W // 16 * (H // 16) * 6):
        if version == 2: dc = int(bits[at:at + 10], 2); dc -= 1024 * (dc > 511); at += 10
        else:
            c = min(i % 6, 2); m = HEAD[c == 2].match(bits, at); size = SIZE[c == 2][m[0]]; at = m.end(); d = 0
            if size: d = int(bits[at:at + size], 2); d -= ((1 << size) - 1) * (d < 1 << size - 1); at += size
            last[c] += d * 4; dc = last[c]
        m = AC.match(bits, at); at = m.end(); out.append((dc, m[1]))
    return q, version, out


def join(q, version, blocks):
    out = []; last = [0, 0, 0]; count = 0
    for i, (dc, ac) in enumerate(blocks):
        if version == 2: out.append(format(dc & 1023, '010b'))
        else:
            c = min(i % 6, 2); d = round((dc - last[c]) / 4); last[c] += d * 4; size = abs(d).bit_length()
            out.append((LUMA if c == 2 else CHROMA)[size] + (format(d if d > 0 else d + (1 << size) - 1, '0%db' % size) if size else ''))
        out.append(ac + '10'); count += 2 + len(ONE.findall(ac))
    bits = ''.join(out) + ('0111111111' if version == 2 else '1111111111'); bits += '0' * (-len(bits) % 32)
    x = bytearray(int(bits, 2).to_bytes(len(bits) // 8, 'big')); x[::2], x[1::2] = x[1::2], x[::2]
    return struct.pack('<4H', ((count + 1) // 2 + 31) // 32 * 32, 0x3800, q, version) + bytes(x)


@functools.lru_cache(200000)
def coarser(ac, q, q2):
    """AC codes for quantiser q -> for q2"""
    out = ''; run = 0
    for t in ONE.findall(ac):
        if t.startswith('000001') and len(t) == 22: r, lv = int(t[6:12], 2), int(t[12:], 2); lv -= 1024 * (lv > 511)
        else: r, lv = READ[t[:-1]]; lv = -lv if t[-1] == '1' else lv
        run += r; lv = round(lv * q / q2)
        if lv: out += code(run, lv); run = 0
        else: run += 1
    return out


def code(run, lv):
    c = CODES.get((run, abs(lv))); return c + '01'[lv < 0] if c else '000001' + format(run, '06b') + format(lv & 1023, '010b')


@functools.lru_cache(200000)
def codes(s, q):
    """8x8 samples (0 = middle grey) -> (DC, AC codes)"""
    if len(set(s)) == 1: return max(-512, min(508, s[0] * 4)), ''
    rows = [[sum(s[8 * j + i] * COS[u][i] for i in range(8)) for u in range(8)] for j in range(8)]; c = [sum(rows[j][u] * COS[v][j] for j in range(8)) for v in range(8) for u in range(8)]; ac = ''; run = 0
    for z in ZIGZAG[1:]:
        lv = max(-511, min(511, round(c[z] * 8 / QUANT[z] / q)))
        if not lv: run += 1; continue
        ac += code(run, lv); run = 0
    return max(-512, min(508, round(c[0] / 2 / 4) * 4)), ac


@functools.lru_cache(20000)
def samples(dc, ac, q):
    """(DC, AC codes) -> 8x8 samples"""
    if not ac: return (round(dc / 4),) * 64
    c = [0.0] * 64; c[0] = dc * 2.0; k = 0
    for t in ONE.findall(ac):
        if t.startswith('000001') and len(t) == 22: run, lv = int(t[6:12], 2), int(t[12:], 2); lv -= 1024 * (lv > 511)
        else: run, lv = READ[t[:-1]]; lv = -lv if t[-1] == '1' else lv
        k += run + 1; c[ZIGZAG[k]] = lv * QUANT[ZIGZAG[k]] * q / 8
    rows = [[sum(c[8 * v + u] * COS[u][x] for u in range(8) if c[8 * v + u]) for x in range(8)] for v in range(8)]
    return tuple(max(-128, min(127, round(sum(rows[v][x] * COS[v][y] for v in range(8))))) for y in range(8) for x in range(8))


def picture(data, H):
    """frame data -> grey picture (to look at; colours left out)"""
    q, version, B = split(data, H); im = Image.new('L', (W, H))
    for i in range(W // 16 * (H // 16) * 6):
        mx, my, b = i // 6 // (H // 16), i // 6 % (H // 16), i % 6 - 2
        if b >= 0: im.paste(Image.frombytes('L', (8, 8), bytes(v + 128 for v in samples(*B[i], q))), (mx * 16 + b % 2 * 8, my * 16 + b // 2 * 8))
    return im


def overlay(data, new, mask, room, words):
    """lay the RGB picture `new` over a frame where `mask` is set; only the 16x16 blocks it touches are coded again"""
    H = new.height; q, version, B = split(data, H); Y, Cb, Cr = (c.load() for c in new.convert('YCbCr').split()); M = mask.load(); blocks = {}
    for i in range(0, len(B), 6):
        ox, oy = i // 6 // (H // 16) * 16, i // 6 % (H // 16) * 16
        if not mask.crop((ox, oy, ox + 16, oy + 16)).getbbox(): continue
        for b in range(6):
            s = samples(*B[i + b], q)
            if b < 2:
                C = Cb if b else Cr
                s = tuple(round(v + (C[ox + k % 8 * 2, oy + k // 8 * 2] - 128 - v) * M[ox + k % 8 * 2, oy + k // 8 * 2] / 255) for k, v in enumerate(s))
            else:
                x, y = ox + b % 2 * 8, oy + (b - 2) // 2 * 8
                s = tuple(round(v + (Y[x + k % 8, y + k // 8] - 128 - v) * M[x + k % 8, y + k // 8] / 255) for k, v in enumerate(s))
            blocks[i + b] = s
    for q2 in range(q, 64):        # the finest quantiser that fits the frame's sectors and the most words a frame of the original has
        x = join(q2, version, [codes(blocks[i], q2) if i in blocks else (dc, ac if q2 == q else coarser(ac, q, q2)) for i, (dc, ac) in enumerate(B)])
        if len(x) <= room and struct.unpack_from('<H', x)[0] <= words: return x


def colour(data, H):
    """frame data -> RGB picture"""
    q, version, B = split(data, H); P = [Image.new('L', (W // 2, H // 2)), Image.new('L', (W // 2, H // 2)), Image.new('L', (W, H))]
    for i in range(W // 16 * (H // 16) * 6):
        mx, my, b = i // 6 // (H // 16), i // 6 % (H // 16), i % 6 - 2; t = Image.frombytes('L', (8, 8), bytes(v + 128 for v in samples(*B[i], q)))
        if b >= 0: P[2].paste(t, (mx * 16 + b % 2 * 8, my * 16 + b // 2 * 8))
        else: P[b + 2].paste(t, (mx * 8, my * 8))
    return Image.merge('YCbCr', (P[2], P[1].resize((W, H)), P[0].resize((W, H)))).convert('RGB')


# ---- the new pictures
def line(text, height, bold=600):
    """one line of text as a mask"""
    f = ImageFont.truetype(FONT, height * 4, layout_engine=ImageFont.Layout.BASIC); f.set_variation_by_axes([bold])
    w = math.ceil(f.getlength(text)); im = Image.new('L', (w + 16, height * 5)); ImageDraw.Draw(im).text((8, 0), text, 255, f)
    return im.resize((round((w + 16) / 4), round(height * 5 / 4)), Image.Resampling.LANCZOS)


@functools.lru_cache(8)
def subtitle(text, H):
    """-> (picture, mask): white letters with a black edge, one or two lines"""
    light = Image.new('L', (W, H)); top = text[0] == '^'; rows = text.lstrip('^').split('|'); assert len(rows) <= 2, text
    for i, t in enumerate(rows):
        m = line(t, 16); assert m.width <= 304, ('too long', t, m.width); t = Image.new('L', (W, H)); t.paste(m, ((W - m.width) // 2, 2 + 17 * i if top else H - 28 - 17 * (len(rows) - 1 - i))); light = ImageChops.lighter(light, t)
    return light.convert('RGB'), light.filter(ImageFilter.MaxFilter(3)).point(lambda v: min(255, v * 2))


# ---- chapter titles: wiped in from the left, faded, then a ripple from the middle uncovers them again
TITLES = {              # film: (first frame of the ripple, first frame of the last fade, last lit frame, edge of the wipe: frame where it is at 0, pixels a frame, title)
    '1_3030': (552, 573, 583, 527, 32, 'Chapter 1', 'Tsunojima'), '1_3025': (259, 279, 291, 233, 30, 'Chapter 2', 'The Mill House'),
    '1_3026': (58, 78, 86, 33, 32, 'Chapter 3', 'Return to Tsunojima'), '1_3027': (238, 258, 267, 212, 32, 'Chapter 4', 'The Labyrinth House'),
    '2_2515': (59, 79, 87, 34, 32, 'Chapter 5', 'Suspicion'), '2_2516': (258, 278, 290, 232, 30, 'Chapter 6', 'The Doll House'),
    '3_3296': (62, 82, 91, 37, 32, 'Chapter 7', 'The Secret of the Blue Mansion'), '3_3297': (252, 272, 281, 226, 33, 'Chapter 8', 'The Clock House'),
    '3_3298': (64, 84, 96, 39, 32, 'Chapter 9', 'The Last Mansion')}


def serif(text, size, wide=290, bold=400):
    """one line in the serif letters as a mask, base line at 1.1 * size"""
    f = ImageFont.truetype(SERIF, size * 4, layout_engine=ImageFont.Layout.BASIC)
    if f.getlength(text) > wide * 4: return serif(text, size - 1, wide, bold)
    try: f.set_variation_by_axes([bold])
    except OSError: pass
    w = math.ceil(f.getlength(text)); im = Image.new('L', (w + 16, size * 6)); ImageDraw.Draw(im).text((8, round(size * 4.4)), text, 255, f, anchor='ls')
    return im.resize((round((w + 16) / 4), round(size * 1.5)), Image.Resampling.LANCZOS)


@functools.lru_cache(9)
def plate(small, big):
    im = Image.new('L', (W, H0)); a, b = serif(small, 15), serif(big, 24); x = min(98, max(16, (W + 20 - b.width) // 2)); im.paste(b, (x, 119 - b.height * 3 // 5)); im.paste(a, (min(70, x + 10) if x > 60 else x + 4, 76 - a.height * 3 // 5)); return im


@functools.lru_cache(200)
def ripple(small, big, age):
    """the picture inside a growing circle, bent at its edge"""
    flat = plate(small, big); src = flat.load(); soft = flat.filter(ImageFilter.GaussianBlur(1.6)).load(); R = 28 + 42 * age; out = Image.new('L', (W, H0)); o = out.load(); cx, cy = 160, 120; grow = 1 + .28 * math.exp(-age / 3)
    for y in range(H0):
        for x in range(W):
            dx, dy = x - cx, y - cy; r = math.hypot(dx, dy)
            if r > R: continue
            k = (1 / grow + 1.3 * (r / R) ** 9); far = r > .8 * R; sx, sy = cx + dx * k, cy + dy * k; ix, iy = int(sx), int(sy); fx, fy = sx - ix, sy - iy
            ring = max(0, 1 - abs(r - R + 2) / 1.5) * 150 * abs(dx) / r if r else 0
            if far: o[x, y] = max(round(ring), min(255, soft[ix, iy] * 2) if 0 <= sx < W and 0 <= sy < H0 else 0)
            elif 0 <= sx < W - 1 and 0 <= sy < H0 - 1: o[x, y] = round((src[ix, iy] * (1 - fx) + src[ix + 1, iy] * fx) * (1 - fy) + (src[ix, iy + 1] * (1 - fx) + src[ix + 1, iy + 1] * fx) * fy)
    return out


def title(film, n):
    """-> what overlay() needs, or None"""
    G, F, E, at, step, small, big = TITLES[film.name]; full = Image.new('L', (W, H0), 255)
    if n < at + 2 or n > E: return None
    text = plate(small, big)
    if n < G:
        edge = (n - at) * step; old = colour(film.frame(n), H0); ramp = Image.new('L', (W, 1)); ramp.putdata([0 if n >= G - 2 else round(255 * max(0, min(1, 1 - (n - at - x / step - 5) / 13))) for x in range(W)])
        text = ImageChops.multiply(text, ramp.resize((W, H0)))
        if edge < W + 24:       # the last view of the house is still there on the right
            grey = old.convert('L').crop((0, 150, W, 235)); cols = grey.resize((W, 1), Image.Resampling.BOX).load(); e = 0
            while e < W and cols[e, 0] < 5: e += 1
            e = min(W, e + 26); mask = Image.new('L', (W, H0)); mask.paste(255, (0, 56, e, 136)); new = old.copy(); new.paste(0, (0, 56, e, 136)); new.paste((235, 235, 235), (0, 0), ImageChops.darker(text, mask)); return new, mask
    elif n < G + 12: text = ripple(small, big, n - G)
    if n >= F: text = text.point(lambda v: round(v * max(0, (E + 1 - n) / (E + 1 - F))))
    return Image.merge('RGB', [text.point(lambda v: v * 235 // 255)] * 3), full


# ---- the opening: two blocks that scroll, three texts that stand still
OPEN = '1_3028'
BLOCKS = [              # frames, top of the first line at a frame, pixels a frame, frames where the Japanese stands on black, lines (one for one, 18 pixels apart; leading spaces count 6 pixels)
    ((14, 290), (88, 30), 1.275, [*range(24, 44, 3), *range(214, 240, 3)], ['As the century draws to its close,', '      in this world, in this country...', 'people had, before they knew it,', 'stopped having <dreams>.', '', 'This world of ours...',
        '          the culture we have built,', '                    our civilisation...', 'What future is it all racing towards?', 'Now that the answer', 'is all too plain to see...', 'how on earth could anyone', 'go on dreaming', 'the sweet dreams of old?']),
    ((250, 318), (107, 262), 0, [*range(262, 284, 3)], ['People stopped having <dreams>.']),
    ((318, 550), (90, 335), 1.09, [*range(338, 372, 4), *range(420, 480, 5)], ['As though determined never to reveal', 'the shape of the future to come,', 'the shadow of a ruin none can escape,', '<reality>, for all the world', 'like the frenzy of a cornered dictator,', 'with all the glitter and din of a dream,', 'did nothing but set people', 'idly, restlessly astir.']),
    ((572, 618), (107, 588), 0, [*range(584, 602, 3)], ['And then...']),
    ((620, 760), (93, 688), 0, [*range(684, 712, 4)], ['...Autumn, 199X.', 'People had, before they knew it,', 'stopped having even <nightmares>.'])]


@functools.lru_cache(5)
def sheet(film, b):
    """-> (the Japanese letters of block b on a long strip, 0-255, the English ones); 10 pixels above the first line"""
    (lo, hi), (y0, n0), v, clean, lines = BLOCKS[b]; h = 18 * len(lines) + 24; jp = Image.new('L', (W, h)); en = Image.new('L', (W, h))
    for n in clean:
        g = colour(film.frame(n), H0).convert('L'); t = round(y0 - v * (n - n0)) - 10; s = Image.new('L', (W, h)); s.paste(g, (0, -t)) if t < 0 else s.paste(g.crop((0, t, W, min(H0, t + h))), (0, 0)); jp = ImageChops.lighter(jp, s)
    for i, t in enumerate(lines):
        if t: m = serif(t.strip(), 13); en.paste(m, (22 + 6 * (len(t) - len(t.lstrip())), 10 + 18 * i + 8 - m.height * 3 // 5 + 1))
    return jp.point(lambda q: max(0, min(255, (q - 45) * 3))), en


def shift(im, y):
    """the strip at height y (fraction counts) on a whole picture"""
    return im.transform((W, H0), Image.Transform.AFFINE, (1, 0, 0, 0, 1, -y), Image.Resampling.BILINEAR)


def mean(im, mask):
    t = sum(mask.histogram()[128:]); return 0 if not t else sum(i * c for i, c in enumerate(im.histogram(mask))) / t


def opening(film, n):
    old = colour(film.frame(n), H0); g = old.convert('L'); new = old; touched = Image.new('L', (W, H0)); hard = lambda m: m.point(lambda v: 255 * (v > 100))
    for b, ((lo, hi), (y0, n0), v, clean, lines) in enumerate(BLOCKS):
        if not lo <= n < hi: continue
        jp, en = sheet(film, b); y = y0 - v * (n - n0) - 10; J, E = shift(jp, y), shift(en, y); K = Image.new('L', (W, H0))
        for i, t in enumerate(lines):       # how light is each line now? it flickers, and some fade
            top = round(y + 10 + 18 * i); a, z = max(0, top - 2), min(H0, top + 16)
            if z - a < 3: continue
            box = (0, a, W, z); m = hard(J.crop(box)); ring = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(7)), m.filter(ImageFilter.MaxFilter(3))); k = (mean(g.crop(box), m) - mean(g.crop(box), ring)) / 95
            if 46 < n < 212: k = 1
            if n > 712: k = (747 - n) / 25       # fades while the sea appears behind it
            K.paste(0 if k < .06 else round(255 * min(1, k)), box)
        lit = K.point(lambda q: 255 * (q > 0)); gone = ImageChops.darker(J.point(lambda q: 255 * (q > 25)).filter(ImageFilter.MaxFilter(5)), lit); keep = ImageChops.invert(gone)
        # letters out: every covered pixel takes the average of the free ones around it
        near, far = (average(new, keep, q) for q in (4, 14)); fill = Image.composite(near[0], far[0], near[1].point(lambda q: min(255, q * 4))); new = Image.composite(new, fill, keep.filter(ImageFilter.GaussianBlur(.7)))
        E = ImageChops.multiply(E, K); edge = E.filter(ImageFilter.GaussianBlur(1.4)).point(lambda q: min(255, q * 2)); new = Image.composite(Image.new('RGB', (W, H0), (12, 11, 10)), new, edge.point(lambda q: q * 3 // 4)); new = Image.composite(Image.new('RGB', (W, H0), (212, 203, 194)), new, E)
        touched = ImageChops.lighter(touched, ImageChops.lighter(gone.filter(ImageFilter.MaxFilter(3)), edge.point(lambda q: 255 * (q > 3))))
    return (new, touched) if touched.getbbox() else None


def average(im, keep, r):
    """-> (every pixel = average of the pixels of `keep` around it, how many there were)"""
    weight = keep.filter(ImageFilter.GaussianBlur(r)); w = weight.tobytes(); out = []
    for c in im.split(): c = ImageChops.multiply(c, keep).filter(ImageFilter.GaussianBlur(r)).tobytes(); out.append(Image.frombytes('L', im.size, bytes(min(255, round(255 * p / q)) if q else 0 for p, q in zip(c, w))))
    return Image.merge('RGB', out), weight


# ---- putting them in
def subtitles():
    """translation/films.tsv -> {film: {frame, from 0: text}}"""
    out = {}
    for r in open(SUBS, encoding='utf-8').read().split('\n'):
        if not r or r[0] == '#': continue
        name, a, b, text = r.split('\t'); at = out.setdefault(name, {})
        for n in range(round(float(a) * FPS), round(float(b) * FPS)): assert n not in at, ('two at once', r); at[n] = text
    return out


class Film:
    def __init__(s, raw, name):
        s.raw = raw; s.name = name; s.at = {}
        for k in range(len(raw) // SEC):
            h = struct.unpack_from('<4HI', raw, k * SEC + 24)
            if h[0] == 0x160 and h[1] == 0x8001 and not raw[k * SEC + 18] & 4: s.at.setdefault(h[4], []).append(k)
        first = min(s.at); s.at = {n - first: v for n, v in s.at.items()}; s.words = max(struct.unpack_from('<H', raw, v[0] * SEC + 56)[0] for v in s.at.values())       # decoded size: the most any frame of this film has
    def __hash__(s): return hash(s.name)
    def __eq__(s, o): return s.name == o.name
    def frame(s, n): return b''.join(s.raw[k * SEC + 56:k * SEC + 56 + DATA] for k in s.at[n])
    def sectors(s, n, data):
        """-> [(sector of the film, its 2,048 bytes)]"""
        out = []
        for i, k in enumerate(s.at[n]):
            head = bytearray(s.raw[k * SEC + 24:k * SEC + 56]); struct.pack_into('<I', head, 12, len(data)); head[20:28] = data[:8]; out.append((k, bytes(head) + data[i * DATA:(i + 1) * DATA].ljust(DATA, b'\0')))
        return out


def frame(film, n, text):
    """-> the new data of frame n, or None when it stays"""
    data = film.frame(n); room = len(film.at[n]) * DATA; made = opening(film, n) if film.name == OPEN and n < 760 else title(film, n) if film.name in TITLES else None
    if text: made = subtitle(text, H0); assert film.name != OPEN or n >= 760
    if not made: return None
    out = overlay(data, *made, room, film.words); assert out, ('does not fit', film.name, n); return out


def spans(a):
    """{file: (first sector, sectors)} of the films; the table's own count is that of the picture data only, so a film goes on until the next file"""
    k = [i for i, (l, c) in enumerate(a.files) if c and a.folder(i) == 83]; ends = sorted(l for l, c in a.files if c) + [len(a.raw) // SEC]; return {i: (a.files[i][0], min(min(e for e in ends if e > a.files[i][0]), a.files[i][0] + 24000) - a.files[i][0]) for i in k}


def films(A, n):
    """{name: (first sector, sectors) on disc n}; the opening and one more are on all discs and are called after disc 1"""
    a = A[n - 1]; sign = lambda a, l, c: (c, hashlib.md5(b''.join(a.read(k, 1) for k in range(l, l + c, 5))).digest()); S = spans(a); here = {sign(a, *v): k for k, v in S.items()}; T = [spans(x) for x in A]; out = {}
    for name in sorted(set(TITLES) | {OPEN} | set(subtitles())):
        d, f = map(int, name.split('_')); k = here.get(sign(A[d - 1], *T[d - 1][f]))
        if k is not None: out[name] = S[k]
    return out


@functools.lru_cache(2)
def load(path, name, lba, count):
    with open(path, 'rb') as f: f.seek(lba * SEC); return Film(f.read(count * SEC), name)


def one(job):
    """up to 40 frames; kept in work/films, so that a new build only does the changed ones"""
    path, name, lba, count, part = job; film = load(path, name, lba, count); key = hashlib.md5(TOOL + repr((name, part)).encode() + hashlib.md5(film.raw).digest()).hexdigest(); kept = KEPT + key
    if not os.path.exists(kept):
        out = [s for n, text in part if (x := frame(film, n, text)) for s in film.sectors(n, x)]; os.makedirs(KEPT, exist_ok=True); part = '%s.%d' % (kept, os.getpid()); pickle.dump(out, open(part, 'wb')); os.replace(part, kept)
    return [(lba + k, b) for k, b in pickle.load(open(kept, 'rb'))]


TOOL = open(os.path.abspath(__file__), 'rb').read()


def patch(A, n, path):
    """-> [(sector, its 2,048 bytes)] of all changed frames of disc n"""
    subs = subtitles(); jobs = []
    for name, (l, c) in films(A, n).items():
        last = max(load(path, name, l, c).at); at = subs.get(name, {}); assert max(at, default=0) <= last, (name, 'ends at %.2f' % (last / FPS)); todo = set(at) | (set(range(14, 760)) if name == OPEN else set(range(TITLES[name][3], TITLES[name][2] + 1)) if name in TITLES else set())
        jobs += [(path, name, l, c, tuple((x, at.get(x)) for x in sorted(todo) if x // 40 == k)) for k in sorted({x // 40 for x in todo})]
    with concurrent.futures.ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 3)) as pool: return [s for r in pool.map(one, jobs) for s in r]


if __name__ == '__main__':
    a = Archive(sys.argv[1])
    if len(sys.argv) < 4:
        n = 0
        for k, (l, c) in spans(a).items():
            f = Film(a.raw[l * SEC:(l + c) * SEC], str(k))
            for x in sorted(f.at)[5::97]: d = f.frame(x); j = join(*split(d, H0)); assert d.startswith(j), (k, x); n += 1
        print('ok', n, 'frames')
    else:
        l, c = spans(a)[int(sys.argv[2].split('_')[1])]; film = Film(a.raw[l * SEC:(l + c) * SEC], sys.argv[2]); subs = subtitles().get(film.name, {}); ns = list(map(int, sys.argv[4:])); w = min(4, len(ns)); out = Image.new('RGB', (w * 480, -(-len(ns) // w) * 360))
        for i, n in enumerate(ns): out.paste(colour(frame(film, n, subs.get(n)) or film.frame(n), H0).resize((480, 360)), (i % w * 480, i // w * 360))
        out.save(sys.argv[3])
