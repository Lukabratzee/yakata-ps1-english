#!/usr/bin/env python3
"""Everything that is written in the game's pictures, in English.

  pictures.py DISC.bin OUT.png        all the changed pictures, before and after

files(archive) -> {file number: new bytes}; no file changes its size. The pictures are ordinary TIMs (tim.py). Words are drawn in colour and every changed pixel gets the nearest colour of
the picture's own palette. A picture is named by its folder and its number in the folder, which are the same on all three discs."""
import math, os, re, struct, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import letters, tim

ASSETS = os.path.join(HERE, '..', 'assets'); PRINT, HAND, BOOK = 'RobotoCondensed', 'CaveatBrush', 'LibreBaskerville'
INK = (24, 24, 24)


def font(name, size, bold=400):
    f = ImageFont.truetype('%s/%s.ttf' % (ASSETS, name), size, layout_engine=ImageFont.Layout.BASIC)
    if name != HAND: f.set_variation_by_axes([bold])
    return f


class Pic:
    """one TIM inside the bytearray of its file"""
    def __init__(s, data, t): s.d, s.t = data, t; s.old = tim.image(bytes(data), t); s.im = s.old.copy()
    def save(s):
        raw = struct.unpack_from('<%dH' % s.t.ccols, s.d, s.t.at + s.t.clut); pal = [tim.rgb(c) for c in raw]; near = {}; v = tim.indexes(bytes(s.d), s.t)
        zero = [i for i, r in enumerate(raw) if r == 0]; a, b = s.old.tobytes(), s.im.tobytes()
        for k in range(len(v)):
            c = tuple(b[3 * k:3 * k + 3])
            if c == tuple(a[3 * k:3 * k + 3]): continue
            if c not in near: near[c] = zero[0] if c == (0, 0, 0) and zero else min((sum((x - y) ** 2 for x, y in zip(c, p)), i) for i, p in enumerate(pal) if raw[i] or not zero)[1]
            v[k] = near[c]
        p = s.t.at + s.t.pixels; q = tim.pack(s.t, v); s.d[p:p + len(q)] = q
    def fill(s, box, c=(0, 0, 0)): s.im.paste(c, box)
    def copy(s, box, dy):
        """cover `box` with the cloth dy lower, made as bright as the cloth here"""
        new = s.old.crop((box[0], box[1] + dy, box[2], box[3] + dy)); mid = lambda im: [sorted(c.tobytes())[im.width * im.height * 3 // 10] for c in im.split()]
        k = [a - b for a, b in zip(mid(s.old.crop(box)), mid(new))]; s.im.paste(Image.merge('RGB', [c.point(lambda v, d=d: v + d) for c, d in zip(new.split(), k)]), box[:2])
    def inpaint(s, box, dark, grow=1):
        """rub out the writing in `box`: every pixel darker than its surroundings by `dark` is filled in from the paper around it"""
        x0, y0, x1, y1 = box; g = s.im.crop(box).convert('L'); m = ImageChops.subtract(g.filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.MaxFilter(5)), g).point(lambda v: 255 * (v > dark))
        for _ in range(grow): m = m.filter(ImageFilter.MaxFilter(3))
        s.heal(x0, y0, m)
    def borrow(s, box, dark, dx, dy, grow=1):
        """like inpaint, but a pixel is replaced by the one dx, dy away: keeps a pattern of the paper"""
        x0, y0, x1, y1 = box; src = s.old; g = s.im.crop(box).convert('L'); m = ImageChops.subtract(g.filter(ImageFilter.MedianFilter(9)), g).point(lambda v: 255 * (v > dark))
        for _ in range(grow): m = m.filter(ImageFilter.MaxFilter(3))
        s.im.paste(src.crop((x0 + dx, y0 + dy, x1 + dx, y1 + dy)), (x0, y0), m)
    def heal(s, x0, y0, m):
        p = s.im.load(); q = m.load(); W, H = m.size; todo = {(x, y) for y in range(H) for x in range(W) if q[x, y]}
        while todo:
            new = {}
            for x, y in todo:
                n = [p[x0 + x + i, y0 + y + j] for i in (-1, 0, 1) for j in (-1, 0, 1) if (x + i, y + j) not in todo and 0 <= x0 + x + i < s.im.width and 0 <= y0 + y + j < s.im.height]
                if n: new[x, y] = tuple(sum(c) // len(n) for c in zip(*n))
            if not new: break
            for (x, y), c in new.items(): p[x0 + x, y0 + y] = c
            todo -= set(new)
    def text(s, box, t, name, size, c=INK, **k): s.sheet(((box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])), box[2] - box[0], box[3] - box[1], t, name, size, c, **k)
    def sheet(s, quad, w, h, t, name, size, c=INK, bold=400, align='centre', valign='middle', lead=1.15, alpha=1.0, dim=None):
        """a page of w x h pixels with the text t ('/' = new line, too long lines are broken), laid on the four corners of `quad`"""
        Z = 6; w, h = round(w), round(h); f = font(name, round(size * Z), bold); L = []
        for part in t.split('/'):
            l = None
            for x in part.split(' '):
                if l and f.getlength(l + ' ' + x) > w * Z: L.append(l); l = x
                else: l = x if l is None else l + ' ' + x
            L.append(l)
        a, d = f.getmetrics(); step = size * lead * Z; H = step * (len(L) - 1) + a + d; wide = max(map(f.getlength, L))
        if H > h * Z + (24 if len(L) == 1 else 6) or wide > w * Z + 1: print('   picture text too big: %d x %d in %d x %d: %s' % (wide / Z, H / Z, w, h, t[:60]))
        im = Image.new('L', (w * Z, h * Z)); dr = ImageDraw.Draw(im); y = {'middle': (h * Z - H) / 2, 'top': 0}[valign]
        for l in L: dr.text(({'centre': (w * Z - f.getlength(l)) / 2, 'left': 0, 'right': w * Z - f.getlength(l)}[align], y), l, 255, f); y += step
        X = [int(min(p[i] for p in quad)) - 1 for i in (0, 1)] + [int(max(p[i] for p in quad)) + 2 for i in (0, 1)]; S = 4
        k = coefficients([((x - X[0]) * S, (y - X[1]) * S) for x, y in quad], [(0, 0), (w * Z, 0), (w * Z, h * Z), (0, h * Z)])
        m = im.filter(ImageFilter.GaussianBlur(1)).transform(((X[2] - X[0]) * S, (X[3] - X[1]) * S), Image.Transform.PERSPECTIVE, k, Image.Resampling.BICUBIC).resize((X[2] - X[0], X[3] - X[1]), Image.Resampling.BOX)
        m = m.point(lambda v: min(255, int(v * 1.25 * alpha))); s.im.paste(Image.new('RGB', m.size, c), (X[0], X[1]), m)
    def pixels(s, x, y, t, c=INK, shade=None):
        """the letters of the dialogue"""
        p = s.im.load()
        for ch in t.translate(letters.PLAIN):
            w, r = letters.GLYPHS[ch]
            for j, v in enumerate(r):
                for i in range(8):
                    if v >> 7 - i & 1:
                        p[x + i, y + j] = c
                        if shade: p[x + i + 1, y + j + 1] = shade
            x += w


def coefficients(a, b):
    """8 numbers for Image.transform: corners a in the result come from corners b"""
    M = []
    for (x, y), (u, v) in zip(a, b): M += [[x, y, 1, 0, 0, 0, -u * x, -u * y, u], [0, 0, 0, x, y, 1, -v * x, -v * y, v]]
    for i in range(8):
        j = max(range(i, 8), key=lambda r: abs(M[r][i])); M[i], M[j] = M[j], M[i]; M[i] = [x / M[i][i] for x in M[i]]
        for r in range(8):
            if r != i: M[r] = [x - M[r][i] * y for x, y in zip(M[r], M[i])]
    return [r[8] for r in M]


# ---- the pictures ----
def buttons(p, words):
    f = font(PRINT, 60, 500)
    for k, w in enumerate(words):
        x, y = k % (p.im.width // 32) * 32, k // (p.im.width // 32) * 20; p.fill((x + 3, y + 3, x + 29, y + 17), (32, 32, 48))
        z = Image.new('L', (156, 84)); d = ImageDraw.Draw(z); L = f.getlength(w); d.text((0, 3), w, 255, f)
        if L > 156: z = Image.new('L', (int(L) + 1, 84)); ImageDraw.Draw(z).text((0, 3), w, 255, f); z = z.resize((156, 84), Image.Resampling.LANCZOS); L = 156
        m = Image.new('L', (156, 84)); m.paste(z, (round((156 - L) / 12) * 6, 0)); m = m.resize((26, 14), Image.Resampling.BOX).point(lambda v: min(255, int(v * 1.35))); p.im.paste((176, 176, 192), (x + 3, y + 3), m)


def signs(p):
    p.fill((10, 0, 92, 10))
    for k, w in enumerate(('Po', 'Pa', 'Bi', 'Se', 'Co', 'Re', 'St', 'We')): p.text((10 + k * 10, 0, 20 + k * 10, 10), w, PRINT, 8, (248, 248, 248), bold=500)


def legend(p):
    for k, t in enumerate(('Save point', 'Baku Shop', 'Fusion Point', 'Baku Crystal', 'Start')): y = (1, 17, 33, 49, 65)[k]; p.fill((33 if k == 0 else 17, y, 122, y + 16)); p.pixels(35 if k == 0 else 19, y + 2, t, (168, 168, 168))


def debug_title(p):
    m = p.im.crop((120, 152, 200, 226)).convert('L').point(lambda v: 255 * (v > 105)).filter(ImageFilter.MaxFilter(3)); p.heal(120, 152, m)
    for k, t in enumerate(('Outside', 'Inside', 'Nightmare World', 'Battle')): p.text((100, 152 + k * 15, 220, 168 + k * 15), t, BOOK, 10, (240, 240, 240))


def cover(p, title, author, spine):
    """a book: gold letters on cloth"""
    gold, dull = (184, 168, 104), (112, 100, 60); im = p.im
    p.copy((74, 23, 158, 44), 28); p.copy((100, 112, 158, 124), -14)
    n = title.count('/') + 1; p.text((73, 23, 157, 44), title, BOOK, 9 if n > 1 else 10.5, gold, bold=500, lead=1.0); p.text((90, 111, 153, 123), author, BOOK, 6.5, dull, align='right')
    strip = im.crop((60, 14, 66, 130)); m = strip.convert('L'); b = strip.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(2)); im.paste(b, (60, 14))
    p.sheet(((66, 16), (66, 126), (60, 128), (60, 18)), 110, 6, spine, BOOK, 5, dull, align='left')


def manuscript(p, t, keep=None):
    """a page of ruled paper; the colours of the paper are the old ones"""
    old = p.old; box = (9, 7, 200, 137); w, h = box[2] - box[0], box[3] - box[1]
    s = old.crop(box).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(6)); p.im.paste(s, box[:2])
    z = (46, 139, 204, 145); p.im.paste(old.crop(z).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)), z[:2]); L = []
    for k, part in enumerate(t.translate(letters.PLAIN).split('/')): L += letters.wrap('~~' + part if k and part and part[0] not in '^P' else part, 184) if part else ['']
    n = 12; pitch = 10.8
    if len(L) > n: print('   manuscript page too long:', len(L), t[:40])
    for k in range(1, n):
        y = box[1] + round(k * pitch)
        for x in range(box[0], box[2], 2): p.im.putpixel((x, y), (168, 144, 96))
    for k, l in enumerate(L[:n]): c = l[:1] == '^'; q = l[:2] == '~~'; l = l.lstrip('^~'); p.pixels(box[0] + ((w - letters.width(l)) // 2 if c else 14 if q else 4), box[1] + round(k * pitch) + 1, l, (48, 44, 40))
    if keep:
        a = old.crop(keep); m = Image.new('L', a.size); q, u = m.load(), a.load()
        for y in range(a.height):
            for x in range(a.width): v = u[x, y]; q[x, y] = 255 * (max(v) < 150 and v[0] - v[2] < 44)     # black ink, not the brown lines
        p.im.paste(a, keep[:2], m)


PAGES = {  # in the order in which they are read
    1750: "^THE DARK HOUSE MURDERS/Prologue//Central Kyushu. In a forest deep in the mountains of Y** County, Kumamoto Prefecture, that strange mansion stands./From Kumamoto City, you travel for more than three hours, first by train and then by bus (just two or three a day). Then, from the centre of the mountain",
    1751: "village of I**, where you arrive, it is several hours on foot, and well over an hour even by car. This being Japan near the end of the twentieth century, that makes it a very remote place indeed./There is a pass there called Domeki Pass. The land is a tangle to begin with, and in summer above all the fog is so thick that even local people easily lose their way. Once over the",
    1752: "pass, you follow a winding mountain path for a long, long way... until at last, hidden in the gloomy forest where it ends, there is a small lake. Many maps do not even show it, so \"pond\" or \"marsh\" might be a better word, but it does have a name of sorts: Lake Kagemi. The people of the district also call it \"Kagemi Bank\" or",
    1753: "\"the Great Ape's Print\". The latter comes from its shape, which is said to be just like the footprint of a gigantic ape./On an islet in this lake stands the mansion./Why was such a mansion built on such an island, so deep in the mountains? Today there is hardly anyone who knows the details. Some say that it makes use of the ruins of a mountain",
    1754: "castle, built many hundreds of years ago, but nobody can say if that is true./The first master of the mansion was Genyo Urado, a man of immense wealth, whose word carried uncommon weight in politics and business. It is said that before and during the war his influence reached even into the military. And yet he was terribly stubborn, the kind of man you would call",
    1755: "an eccentric. He bought up all of the forest around, built his mansion, and shut himself up in it day after day. He hardly ever showed himself in public, and hardly ever had guests... How much of this is true and how much is false is unclear, but such are the stories told to this day./The descendants of this Genyo Urado are said to have lived in",
    1756: "the mansion for generations. But few can say for certain who lives there now, or what kind of people they are./\"Never cross Domeki Pass.\"/That is what the old folk of I** village are said to teach the children. And not only because it is easy to get lost there. They do not want the children to go near the forest beyond the pass, the lake, or the mansion.",
    1757: "\"Something evil dwells there.\" There are old people who will tell you so in all seriousness. A dreadful calamity is sure to fall on those who visit. So you must not go into that forest without good cause. You must not go near that lake. You must not go up to that mansion.../By now there are surely not many who believe",
    1758: "such words just as they stand, and yet it seems that they cannot be dismissed as mere nonsense either. For it is a fact that a number of disturbing incidents have happened in this district in the past. And it is also a fact that the mansion seems to have been connected with every one of them in some way./The mansion was built",
    1759: "a very long time ago: in the middle, or some say at the end, of the Meiji era. The site being so unusual, it is not hard to imagine what a difficult undertaking it was, and how enormous a sum of money it must have cost./The mansion takes up the whole of the islet in the lake and is surrounded by a high stone wall, which looks",
    1760: "like nothing so much as the rampart of a castle. Within it a sinister residence of several wings and towers crouches, pitch-black./\"Pitch-black\" is by no means a figure of speech. The building is like a cluster of gigantic, misshapen creatures, and nearly all of its exterior, walls, doors, roofs and chimneys, is quite literally painted over in",
    1764: "a lustreless, inky black./This appearance, so strange at first glance, is the first reason why the mansion, \"the Urado residence beyond the pass\", came to have another name not long after it was built. When the people of the district speak that name, it is said, there is always a certain awe and loathing in their voices.",
    1762: "And that name is \"the Dark House\"./Since it was built, the mansion has been repaired and altered many times. There have been simple extensions, and there have been wings rebuilt after accidental fires. The last major work was done several decades ago, and it seems to have been a repair on quite a large scale.",
    1763: "Now, about a certain person who took part in that last great work, we should already share some knowledge./He later built a number of curious mansions all over the country and became known as an eccentric architect. In the autumn of 1985 he met a dramatic death in the Blue Mansion, the home he had designed for himself on Tsunojima, Oita Prefecture, Kyushu.",
    1761: "His name was Seiji Nakamura./In some circles he was even called a \"genius\". In his life of some forty-six years, he once lent a hand in the repair of the mansion in question: the Dark House. What did it really mean for him? Of the people who know that, too, hardly any are left today."}


def comic(p, n):
    white = (248, 248, 240)
    def T(box, t, size, *more):
        for b in (box,) + more: p.fill(b, white)
        p.text(box, t, HAND, size, INK, lead=.95)
    if n == 1744: p.fill((0, 0) + p.im.size, white); p.text((5, 16, 205, 70), "The Giant Maze/House Murders", BOOK, 17, INK, lead=1.1); p.text((5, 82, 205, 110), 'Masahiko Kikuni', BOOK, 12, INK)
    if n == 1745: T((138, 7, 203, 100), "DAMN IT, SABU! YOU SAID, \"I'M GREAT AT MAZES, LEAVE IT TO ME\", AND YOU'RE NO USE AT ALL!!", 10.5, (142, 98, 194, 107))
    if n == 1746: T((149, 6, 201, 88), "IF WE DON'T GET OUT OF HERE SOON, THEY'LL KNOW WE DID IT! DON'T YOU GET THAT?!", 9); T((79, 8, 127, 58), "I KNOW, BRO. I WON'T FIND THE WAY IF YOU RUSH ME...", 9, (86, 58, 120, 67)); T((13, 86, 42, 126), "HUH? WHAT'S THAT?", 9)
    if n == 1747: T((139, 7, 202, 86), "WE WERE ASLEEP IN OUR ROOM. NEVER SET FOOT OUTSIDE. IF YOU SAY WE WERE IN THE MAZE, YOU'VE GOT PROOF, MR. DETECTIVE?", 8.8, (150, 86, 202, 94), (180, 92, 200, 98), (157, 92, 183, 95)); T((8, 80, 42, 124), "OF COURSE I DO.", 9)
    if n == 1748: T((129, 8, 201, 60), "SABU HAD THIS ON HIM. THE MAZE'S STAMP CARD. AND IT'S COMPLETE.", 9, (138, 60, 170, 65)); T((63, 6, 106, 47), "WHAT DID YOU THINK YOU WERE DOING?!", 9, (64, 46, 78, 53)); T((9, 8, 47, 42), "SORRY... I COULDN'T RESIST...", 9, (14, 40, 34, 50))


def author(p):
    g = (224, 224, 224); p.fill((15, 15, 116, 115), g); p.fill((110, 32, 126, 60), g)
    p.text((14, 12, 117, 120), "Hello, Takemoto here./They asked me for a drawing of some sort, so here's an advert./Please look out for my new full-length manga (no title yet), coming out soon. It's a Tomohisa Makiba story.", HAND, 10.5, INK, lead=1.05)


def crows(p):
    w = (248, 248, 248); p.fill((48, 0, 160, 7), w); p.fill((62, 134, 137, 143), w)
    p.text((5, 0, 205, 9), "\"The Three Crows of the Go Institute\", from the Tomohisa Makiba series", HAND, 7.5, INK); p.text((3, 134, 137, 144), "Please look out for the books they appear in!", HAND, 7.5, INK)


def notes(p, n):
    if n == 1538: p.inpaint((78, 34, 120, 122), 14, 2); p.sheet(((117, 32), (147, 38), (106, 128), (76, 119)), 92, 30, '', HAND, 8); p.sheet(((121, 34), (91, 128), (75, 122), (105, 31)), 96, 16, 'Mr. ..... Koga', HAND, 15, (40, 44, 40))
    if n in (1539, 1716):
        im = p.im; p.inpaint((60, 14, 151, 128), 14, 1)
        for k in range(14): ImageDraw.Draw(im).line((61, 22 + k * 7.85, 147, 22 + k * 7.85), (120, 116, 100) if n == 1539 else (110, 110, 100))
        for k, t in enumerate(("    may be connected", "    This is very import-", "ant.            my", "believe    instructions", "                         you", "must, without fail, come", "to Tsunojima in Kyushu", "To do so            your", "mission. Even now, when", "people no longer dream,", "you          nightmares", "still have", "Why do you    nightmare")): p.text((62, 14.5 + k * 7.85, 150, 24 + k * 7.85), t, BOOK, 6.6, (40, 36, 32), align='left')
    if n == 1540: p.inpaint((40, 45, 172, 104), 14, 1); p.sheet(((36, 47), (145, 40), (174, 90), (68, 101)), 118, 52, "The defiled male's lust/    to disappointment./The small child's innocence/    to joy.", HAND, 11.5, (24, 20, 32), align='left', lead=.95)
    if n == 1573:
        p.inpaint((55, 28, 142, 114), 14, 1); Q = lambda a, b: tuple((37 + 79 * u + 55 * v, 32 - 18 * u + 97 * v) for u, v in ((.1, a), (.93, a), (.93, b), (.1, b)))
        p.sheet(Q(.05, .20), 70, 16, 'INSTRUCTIONS', PRINT, 11, (24, 20, 28), bold=700)
        p.sheet(Q(.23, .95), 70, 74, "If the elevator is out of order, inspect the control room in the basement./[HOW TO ENTER]/When the white lovers embrace, \"Love\" opens the door./[HOW TO INSPECT]/Turn all switches OFF, and then turn them ON.", PRINT, 6.4, (24, 20, 28), bold=600, align='left', lead=1.05)
    if n == 1593: p.inpaint((60, 34, 164, 96), 14, 1); p.sheet(((107, 25), (174, 45), (118, 113), (46, 90)), 78, 82, "Still the swaying of Libra./With all of the stars, make it level./Then the last door shall open.", HAND, 11.5, (24, 20, 28), align='left', lead=.95)
    if n == 1603: p.borrow((48, 46, 162, 76), 30, 11, 22, 1); p.sheet(((52, 46), (162, 62), (168, 77), (58, 61)), 112, 16, 'For a Splendid Downfall', HAND, 12, INK)
    if n == 1633: p.inpaint((50, 42, 170, 92), 45, 1); p.sheet(((50, 41), (166, 54), (164, 78), (46, 66)), 122, 26, "In front of the Blue Mansion, Tsunojima./With the architect Seiji Nakamura.", HAND, 8.4, (32, 32, 32), align='left'); p.sheet(((118, 74), (152, 80), (150, 94), (114, 88)), 36, 14, 'Koyo', HAND, 14, (32, 32, 32))
    if n == 1586: p.fill((85, 61, 104, 69), (200, 200, 196)); p.text((85, 61, 104, 69), 'DAIGINJO', PRINT, 5, INK, bold=600); p.fill((84, 92, 104, 121), (184, 184, 180)); p.text((83, 91, 105, 122), 'KAMO/WATER/SAKE', PRINT, 7.5, INK, bold=700, lead=1.1)
    if n == 1696: p.text((163, 84, 208, 112), '"The Spirit/of the Doll"', HAND, 9, (72, 64, 72), lead=.95); p.text((1, 84, 42, 112), 'Natsuhiko/Kyogoku', HAND, 9, (72, 64, 72), lead=.95)


BOOKS = {1595: ('The House of the/Meditating Poet', 'Y. Miyagaki', 'The House of the Meditating Poet'), 1596: ('The Poison Fang/in the Dark', 'M. Kamiya', 'The Poison Fang in the Dark'), 1597: ('The Message/Behind Glass', 'K. Horinouchi', 'The Message Behind Glass'),
         1598: ('The Deformed/Wing', 'M. Mifune', 'The Deformed Wing'), 1767: ('The Head of/the Minotaur', 'U. Ogi', 'The Head of the Minotaur')}
D1 = {1: 13, 13: 1063, 20: 1537, 79: 2402}     # first file of these folders on disc 1; the lists here use the numbers of disc 1


def work():
    """(folder, file on disc 1, number of the TIM, what to do)"""
    yield 13, 1063, None, None
    W = [(1, 17, 0, debug_title), (79, 2436, 0, legend)]
    W += [(20, n, 0, lambda p, n=n: cover(p, *BOOKS[n])) for n in BOOKS] + [(20, n, 0, lambda p, n=n: manuscript(p, PAGES[n])) for n in PAGES]
    W += [(20, n, 0, lambda p, n=n: notes(p, n)) for n in (1538, 1539, 1716, 1540, 1573, 1593, 1603, 1633, 1586, 1696)] + [(20, n, 0, lambda p, n=n: comic(p, n)) for n in range(1744, 1749)]
    W += [(20, 1743, 0, crows), (20, 1749, 0, author), (20, 1765, 0, lambda p: manuscript(p, "//^For the rest, await the novel.", (126, 44, 158, 138)))]
    yield from W


ICONS = {0x4838: lambda p: buttons(p, ('Magic', 'Move', 'Attack', 'Defend', 'Items', 'Retreat')), 0x4ff8: lambda p: buttons(p, ('Party', 'Items', 'Fuse', 'Magic', 'Equip', 'Status', 'Memo', 'Map', 'Data')), 0x42a0: signs,
         0x60b8: lambda p: (p.fill((0, 28, 40, 42)), p.text((0, 27, 40, 42), 'Confused', PRINT, 10.5, (248, 248, 248)))}


def pictures(a, only=()):
    """[(file number, bytearray, Pic)], drawn but not saved"""
    base = {f: a.folders[f] - D1[f] for f in D1}; o = []
    for f, n, k, do in work():
        if only and n not in only: continue
        i = n + base[f]; d = bytearray(a.data(i)); T = [t for t in tim.scan(bytes(d))]
        for t, g in [(t, ICONS[t.at]) for t in T if t.at in ICONS] if f == 13 else [(T[k], do)]: p = Pic(d, t); g(p); o.append((i, d, p))
    return o




def files(a):
    o = {}
    for i, d, p in pictures(a): p.save(); o[i] = d
    return {i: bytes(d) for i, d in o.items()}


if __name__ == '__main__':
    from archive import Archive
    a = Archive(sys.argv[1]); only = {int(v) for v in sys.argv[3:]}; P = pictures(a, only); x = y = r = 0; W = 1704; m = Image.new('RGB', (W, 9000), (80, 0, 80))
    for i, d, p in P:
        old = p.old; p.save(); new = tim.image(bytes(d), p.t); z = 2; w, h = old.size
        if x + 2 * w * z + 12 > W: x = 0; y += r + 6; r = 0
        for im in (old, new): m.paste(im.resize((w * z, h * z), 0), (x, y)); x += w * z + 4
        x += 4; r = max(r, h * z)
    m.crop((0, 0, W, y + r)).save(sys.argv[2])
