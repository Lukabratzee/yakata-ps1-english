"""The hook in the one routine that draws text (80047454): rows of ASCII letters are drawn with their own widths across the game's cells of 12 pixels.
Everything after that (typewriter, sprites, windows) sees ordinary cells. Code and letters stand on the last characters of the kanji font, which English does not use."""
import struct
from letters import font, MOVED
from mipsasm import assemble

BASE = 0x80080200; END = 0x80081570
SRC = '''
entry:                           # s1 text, s2 s3 place in the letter store, s6 its corner, 0x68(sp) the text's record, 0x28(sp) number of codes written
  lw $v0, 0x5c($sp)
  lui $v1, 0x8004
  addiu $v1, $v1, -0xdcc         # 8003f234: the letters to choose from (names) stay in their cells
  beq $v0, $v1, two
  andi $a1, $s2, 0xffff
  lbu $v0, 0($s1)
  addiu $v1, $zero, 0x7f
  beq $v0, $v1, tab
  nop
  jal letter
  nop
  bltz $v0, old
  nop
  lui $t9, HI
  ori $t9, $t9, ACC
  addiu $t0, $t9, 44
clear:
  sw $zero, 0($t9)
  addiu $t9, $t9, 4
  bne $t9, $t0, clear
  nop
  move $fp, $zero                # pixels in use
next:
  jal letter
  nop
  bltz $v0, special
  nop
  addu $s1, $s1, $v1
  sll $t0, $v0, 3
  sll $t1, $v0, 2
  addu $t0, $t0, $t1
  lui $t1, HI
  ori $t1, $t1, FONT
  addu $t0, $t0, $t1             # step, 11 rows
  lbu $t2, 0($t0)
  lui $t9, HI
  ori $t9, $t9, ACC
  addiu $t3, $t9, 44
rows:
  lbu $t4, 1($t0)
  lw $t5, 0($t9)
  sll $t4, $t4, 24
  srlv $t4, $t4, $fp
  or $t5, $t5, $t4
  sw $t5, 0($t9)
  addiu $t9, $t9, 4
  bne $t9, $t3, rows
  addiu $t0, $t0, 1
  addu $fp, $fp, $t2
  sltiu $v0, $fp, 12
  bnez $v0, next
  nop
  jal cell
  nop
  b next
  addiu $fp, $fp, -12
special:
  lbu $v0, 0($s1)
  addiu $v1, $zero, 12           # 0C n: a name, put into the text as the game does it
  bne $v0, $v1, done
  nop
  lui $a0, 0x8009
  lw $a0, -0x5620($a0)
  jal 0x80050620
  addiu $a1, $s1, 1
  move $s1, $v0
  lui $v1, 0x8009
  lbu $v0, 0($s1)
  addiu $v1, $v1, -0x4f30
  sll $v0, $v0, 2
  addu $v0, $v0, $v1
  lw $a1, 0($v0)
  jal 0x800494cc
  move $a0, $s1
  b next
  nop
done:
  beqz $fp, leave
  nop
  jal cell
  nop
leave:
  lbu $v0, 0x28($sp)
  nop
  addiu $v0, $v0, -1
  sb $v0, 0x28($sp)
  j 0x80047880
  nop
tab:                             # 7F 80+n: go on at column n (4 pixels each) of the line; one blank for the sprites
  lbu $s2, 1($s1)
  addiu $s1, $s1, 2
  addiu $s2, $s2, -0x80
  lw $t0, 0x68($sp)
  lbu $t1, 0x28($sp)
  lw $v1, 0($t0)
  addiu $v0, $zero, 0x20
  addu $v1, $v1, $t1
  sb $v0, 0($v1)
  j 0x80047880
  nop
old:
  lbu $v0, 0($s1)
  nop
  sltiu $v0, $v0, 0x40
  beqz $v0, two
  andi $a1, $s2, 0xffff
  j 0x8004783c
  nop
two:
  j 0x800477f0
  nop

small:                           # 01-06 n small letters (800474f4): numbers, blanks and wide letters only; before English the code is skipped
  lbu $t0, 1($s1)
  nop
  addiu $t0, $t0, -0x41
  sltiu $t0, $t0, 0x3a
  beqz $t0, digits
  nop
  j 0x800474c0
  addiu $s1, $s1, 1
digits:
  lbu $t0, 0($s1)
  j 0x800474fc
  move $s4, $zero

letter:                          # v0 = number of the letter at s1 or -1, v1 = its bytes
  lbu $v0, 0($s1)
  addiu $v1, $zero, 0x82
  beq $v0, $v1, wide
  addiu $v0, $v0, -32
  sltiu $v1, $v0, 95
  beqz $v1, none
  addiu $v1, $v0, -14            # 2E 2F 3E are commands
  sltiu $v1, $v1, 2
  bnez $v1, none
  addiu $v1, $v0, -30
  beqz $v1, none
  nop
  jr $ra
  addiu $v1, $zero, 1
wide:
  lbu $v0, 1($s1)
  nop
  addiu $v1, $v0, -0x60
  sltiu $v1, $v1, 26
  bnez $v1, take
  addiu $v0, $v0, -63
  addiu $v1, $v0, -66
  sltiu $v1, $v1, 26
  beqz $v1, none
  addiu $v0, $v0, -1
take:
  jr $ra
  addiu $v1, $zero, 2
none:
  jr $ra
  addiu $v0, $zero, -1

cell:                            # the first 12 pixels become a cell
  lui $t9, HI
  ori $t9, $t9, ACC
  sw $ra, 68($t9)
  addiu $a1, $t9, 44
  move $t0, $a1
  addiu $t3, $t9, 44
  move $t1, $t9
bits:
  lw $v0, 0($t1)
  nop
  srl $v1, $v0, 24
  sb $v1, 0($t0)
  srl $v1, $v0, 16
  andi $v1, $v1, 0xf0
  sb $v1, 1($t0)
  sll $v0, $v0, 12
  sw $v0, 0($t1)
  addiu $t1, $t1, 4
  bne $t1, $t3, bits
  addiu $t0, $t0, 2
  lui $v1, 0x8009
  lbu $v1, -0x5630($v1)
  lui $s0, 0x8009
  lw $s0, -0x562c($s0)
  sll $v0, $v1, 1
  addu $v0, $v0, $v1
  sll $v0, $v0, 5
  addu $s0, $s0, $v0
  addiu $v1, $v1, 1
  andi $v1, $v1, 0x5f
  lui $at, 0x8009
  sb $v1, -0x5630($at)
  move $a0, $s0
  jal 0x8004731c
  addiu $a2, $zero, 2
  lhu $v0, 0($s6)
  lhu $v1, 2($s6)
  addu $v0, $v0, $s2
  addu $v1, $v1, $s3
  sh $v0, 0x10($sp)
  sh $v1, 0x12($sp)
  addiu $v0, $zero, 4
  sh $v0, 0x14($sp)
  addiu $v0, $zero, 14
  sh $v0, 0x16($sp)
  addiu $a0, $sp, 0x10
  move $a1, $zero
  move $a2, $zero
  jal 0x800524f0
  move $a3, $zero
  addiu $v0, $zero, 12
  sh $v0, 0x16($sp)
  addiu $a0, $sp, 0x10
  jal 0x80052618
  move $a1, $s0
  lw $t0, 0x68($sp)
  lbu $t1, 0x28($sp)
  lhu $v0, 12($t0)
  lw $v1, 0($t0)
  addiu $v0, $v0, 1
  sh $v0, 12($t0)
  addu $v1, $v1, $t1
  addiu $v0, $zero, 0x40
  sb $v0, 0($v1)
  addiu $t1, $t1, 1
  sb $t1, 0x28($sp)
  addiu $s2, $s2, 3
  lh $v0, 4($s6)
  nop
  sll $v1, $v0, 1
  addu $v1, $v1, $v0
  bne $s2, $v1, same
  nop
  move $s2, $zero
  addiu $s3, $s3, 14
same:
  lui $t9, HI
  ori $t9, $t9, ACC
  lw $ra, 68($t9)
  nop
  jr $ra
  nop

cells12:                         # instead of strlen (80050670) where the game halves it to count cells: 2 x the cells of 12 (8) pixels that the text a0 needs
  b measure
  addiu $t2, $zero, 12
cells8:
  addiu $t2, $zero, 8
measure:
  move $v0, $zero
  move $t3, $zero                # the widest line
  addiu $t4, $zero, 1            # lines
more:
  lbu $t0, 0($a0)
  addiu $a0, $a0, 1
  beqz $t0, line
  addiu $t1, $zero, 0x2f
  beq $t0, $t1, line
  addiu $t1, $zero, 13
  beq $t0, $t1, line
  sltiu $t1, $t0, 7
  bnez $t1, little
  addiu $t1, $t0, -32
  bltz $t1, more
  slti $v1, $t1, 95
  beqz $v1, double
  sll $v1, $t1, 3
  sll $t1, $t1, 2
  addu $v1, $v1, $t1
  lui $t1, HI
  ori $t1, $t1, FONT
  addu $v1, $v1, $t1
  lbu $v1, 0($v1)
  b more
  addu $v0, $v0, $v1
double:
  addiu $a0, $a0, 1
  b more
  addiu $v0, $v0, 12
little:                          # n letters of 8 pixels, 2 bytes each
  sll $t1, $t0, 1
  addu $a0, $a0, $t1
  sll $t1, $t0, 3
  b more
  addu $v0, $v0, $t1
line:
  slt $t1, $t3, $v0
  beqz $t1, narrower
  nop
  move $t3, $v0
narrower:
  move $v0, $zero
  bnez $t0, more
  addiu $t4, $t4, 1
  move $v0, $t3
  move $v1, $zero
one:
  slt $t0, $zero, $v0
  beqz $t0, divided
  nop
  subu $v0, $v0, $t2
  b one
  addiu $v1, $v1, 2
divided:
  addiu $t4, $t4, -1
  jr $ra
  move $v0, $v1
window:                          # part 5, 80099e34: size of a window for the text a0; to a1 small letters, a2 large ones, a3 lines
  move $t8, $ra
  jal cells12
  nop
  srl $v0, $v0, 1
  sb $zero, 0($a1)
  sb $v0, 0($a2)
  jr $t8
  sb $t4, 0($a3)

options:                         # 80039a68, choices: the game goes through them by two bytes; a0 = this byte
  sltiu $v0, $a0, 0x80
  bnez $v0, english
  addiu $a3, $a3, 1
  addiu $a3, $a3, 1
  addiu $t1, $t1, 1
english:
  j 0x8003994c
  nop
choices:                         # 80039aac: t2 = cells of the widest one, a2 = their number - 1
  move $t8, $ra
  lui $v0, 0x8009
  lw $v0, -0x5640($v0)
  nop
  jal cells12
  lw $a0, 0($v0)
  srl $t2, $v0, 1
  move $t3, $zero
  lui $a0, 0x8007
  move $ra, $t8
  j 0x80039ab4
  addiu $a1, $zero, 6

cursor:                          # names: v0 = pixels of the first a3 letters of the name being written
  lui $t0, 0x8009
  lw $t0, -0x55c8($t0)
  move $v0, $zero
  addu $t3, $t0, $a3
step:
  beq $t0, $t3, there
  lbu $t1, 0($t0)
  addiu $t0, $t0, 1
  addiu $t1, $t1, -32
  bgez $t1, sum
  nop
  addiu $t1, $zero, 0
sum:
  sll $t2, $t1, 3
  sll $t1, $t1, 2
  addu $t2, $t2, $t1
  lui $t1, HI
  ori $t1, $t1, FONT
  addu $t2, $t2, $t1
  lbu $t2, 0($t2)
  b step
  addu $v0, $v0, $t2
there:
  jr $ra
  nop

grid:                            # names: the letter of column a0, line a1 as the grid shows it (2 bytes to a2)
  sll $t0, $a1, 3
  sll $t1, $a1, 1
  addu $t0, $t0, $t1
  addu $t0, $t0, $a1
  addu $t0, $t0, $a0
  sll $t0, $t0, 1
  lui $t1, HI
  ori $t1, $t1, WIDE
  addu $t0, $t0, $t1
  lhu $t0, 0($t0)
  jr $ra
  sh $t0, 0($a2)
put:                             # and as it is written into the name (1 byte)
  sll $t0, $a1, 3
  sll $t1, $a1, 1
  addu $t0, $t0, $t1
  addu $t0, $t0, $a1
  addu $t0, $t0, $a0
  lui $t1, HI
  ori $t1, $t1, NARROW
  addu $t0, $t0, $t1
  lbu $t0, 0($t0)
  jr $ra
  sb $t0, 0($a2)
'''

# The letters for names: the game's grid of 10 lines of 11 places, * = no letter there, S the button that wrote katakana (now a blank), R C D reset, clear, done
GRID = """ABCDE*abcde
FGHIJ*fghij
KLMNO*klmno
PQRST*pqrst
UVWXY*uvwxy
Z.,'-*z!?&:
01234*56789
+*=*/*()#%~
$@";_*S**R*
[*<*>*C**D*""".split('\n')
LABELS = b'Space/Reset  \x7f\x88Clear  \x7f\x90OK          \0'     # 32 pixels each
LETTERS = 8                                              # of a name (they were 5 of two bytes)
CELLS = {12: (0x8002cc44, 0x80036cf8, 0x80037c48, 0x8003e208), 8: (0x80048f1c, 0x8004dd48)}; CELLS8 = (0x800c3658, 0x800c4f70)   # calls of strlen; the last two in program part 8
NAMES = """8003e348 addiu $v1, $zero, N
8003e4b0 sltiu $v0, $v0, N
8003e4b8 addiu $v0, $zero, N1
8003f008 sltiu $v0, $v0, N
8003f010 addiu $v0, $zero, N1
8003e408 sra $v1, $v1, 0
8003e418 sll $a0, $v0, 0
8003e5f4 sll $a2, $a2, 0
8003ef60 sra $v1, $v1, 0
8003ef70 sll $a0, $v0, 0
8003f0a0 sll $v0, $v0, 0
8003f634 sll $v0, $v0, 0
8003f658 sll $a2, $a2, 0
8003f824 sll $v1, $v1, 0
8003f82c lbu $v0, -1($v1)
8003f85c sll $v0, $v0, 0
8003f4b0 sll $a3, $v0, 3
8003f4bc sll $a3, $a3, 0
8003f678 sll $a3, $v0, 3
8003f684 sll $a3, $a3, 0
8003f8a8 sll $a3, $v0, 3
8003f8b4 sll $a3, $a3, 0
8003f404 sll $v0, $v1, 3
8003f40c sll $v0, $v0, 0
8003f430 jal cursor
8003f434 nop
8003f438 nop
8003ed38 addiu $v1, $zero, 32
8003ed78 addiu $v0, $zero, 0
8003e5a8 lui $a2, HI
8003e5ac addiu $a2, $a2, LABELS
8003e5b4 addiu $a3, $zero, 96
8003eef4 addiu $v0, $zero, 0xee
8003e700 lui $a0, HI
8003e708 addiu $a0, $a0, grid
8003ef14 lui $a0, HI
8003ef28 lui $a0, HI
8003ef30 addiu $a0, $a0, put
8003f130 addiu $a0, $a0, put"""


def install(ram, part):
    """ram(address, bytes) writes into the program, part(number, address, bytes) into one of its packed parts"""
    f = font(); acc = BASE + len(f); wide = acc + 72; g = ''.join(GRID); assert len(g) == 110
    sign = {"'": '’', '"': '”', ' ': '　'}; name = [' ' if c == 'S' and k > 80 or c == '*' or k > 80 and c in 'RCD' else c for k, c in enumerate(g)]
    f += bytes(72) + b''.join(sign.get(c, chr(ord(c) + 0xfee0)).encode('cp932') for c in name) + ''.join(MOVED.get(c, c) for c in name).encode() + b'\0\0'; labels = BASE + len(f); f += LABELS + bytes(-len(LABELS) % 4)
    code = BASE + len(f); assert code % 4 == 0; at = {}
    fill = lambda s: s.replace('HI', '0x%x' % (BASE >> 16)).replace('FONT', '0x%x' % (BASE & 0xffff)).replace('ACC', '0x%x' % (acc & 0xffff)).replace('WIDE', '0x%x' % (wide & 0xffff)).replace('NARROW', '0x%x' % (wide + 220 & 0xffff))
    c = assemble(fill(SRC), code, at); assert code + len(c) <= END, hex(code + len(c))
    ram(BASE, f + c); ram(0x800477dc, assemble('j 0x%x\nnop' % code, 0x800477dc))
    ram(0x800474f4, assemble('j 0x%x\nnop' % at['small'], 0x800474f4))
    for a, k in ((0x80039a68, 'options'), (0x80039aac, 'choices')): ram(a, assemble('j 0x%x\nnop' % at[k], a))
    for n, l in CELLS.items():
        for a in l: ram(a, assemble('jal 0x%x' % at['cells%d' % n], a))
    part(5, 0x80099e34, assemble('j 0x%x\nnop' % at['window'], 0x80099e34))
    for a in CELLS8: part(8, a, assemble('jal 0x%x' % at['cells12'], a))
    for l in NAMES.split('\n'):
        a, s = l.split(' ', 1); a = int(a, 16); s = fill(s).replace('LABELS', '0x%x' % (labels & 0xffff)).replace('N1', str(LETTERS - 1)).replace(', N', ', %d' % LETTERS)
        for k in ('grid', 'put'): s = s.replace(k, '0x%x' % (at[k] & 0xffff))
        ram(a, assemble(s, a, dict(at)))
    return code + len(c)
