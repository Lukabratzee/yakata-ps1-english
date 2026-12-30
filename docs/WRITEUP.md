# How the translation works

Written for anyone who wants to improve the translation or do the same to another game. The program is the same on all three discs; addresses are where it stands in memory.

## 1. What is on the discs
| what | where |
|---|---|
| program | `SLPS_010.45` (046, 047), sector 40, loaded at 0x80018000 (file offset + 0x800) |
| archive | `CD.IMG`, all other files. `CDRTBL.DAT` (sector 23) lists them: minute, second, frame in BCD, a zero, number of sectors. `FDTBL.DAT` (sector 38): first file of each folder |
| free room | `XXXXXXXX`, 13,500 sectors that nothing reads: longer files go there, and `CDRTBL` points to them |

[`tools/archive.py`](../tools/archive.py) lists and reads it. The folders that matter:

| folder | what |
|---|---|
| 0 | parts of the program, packed (files 4-11, [`tools/lz.py`](../tools/lz.py)), unpacked to 0x80095A18: saving, outdoors, indoors, battle, films, map … The variable at 0x8008AB4C says which one runs |
| 12 | house plans of the Map screen |
| 13 | menu pictures, items, magic, fusion, memos |
| 15-76 | **event scripts with all the text** |
| 17, 18, 84 | monsters |
| 20 | pictures shown in the story: letters, notes, books, a comic, a manuscript |
| 79 | maps of the Nightmare Worlds |
| 83 | films. For these the "number of sectors" in `CDRTBL` is the number of frames; a film ends where the next file begins |
| 85 | staff roll |
| 9, 11 | sounds; voices and music |

## 2. The script
The event scripts are bytecode. The interpreter is at 0x8001E740, its table of commands at 0x8006C930 (number = command xor 0x80).
[`tools/script.py`](../tools/script.py) knows all 160 commands and their lengths, so a file can be taken apart and put together again with text of any length; jumps are made anew. The most useful ones:

| bytes | what |
|---|---|
| `80` / `82` text `00` | a page of text; `/` new line, `15` begins the answers of a question (`84`) |
| `85 a b c`, `86` | portrait; vowels for the movement of the mouth |
| `87 …` | show a picture of folder 20 |
| `91 id16 n` | give an item |
| `AA` | save; `BF` battle; `CC` go to a map; `F4 nn` play film nn |
| `14 10 var16 00 2F 10 value16 00 00` | set a variable |

[`tools/text.py`](../tools/text.py) numbers every different text once, for all three discs together.

## 3. Letters: the hook
The game puts 12-pixel cells into a letter store and builds everything (typewriter, windows, sprites) out of cells. [`tools/hook.py`](../tools/hook.py) keeps that:

| address | what |
|---|---|
| **0x800477DC** | in the one routine that draws text (0x80047454). New: a run of ASCII letters is drawn with the width of each letter, and cut into cells of 12 pixels |
| 0x800474F4 | the small numbers inside text; English behind them stays text |
| 0x80039A68, 0x80039AAC | choices went through the text by two bytes and counted letters; now one byte, and pixels |
| 0x8002CC44, 0x80036CF8, 0x80037C48, 0x8003E208, 0x80048F1C, 0x8004DD48 | places that used the length of a string as its width |
| 0x8003E348-0x8003F8B4 | entering a name: a keyboard of Latin letters, eight letters for a name |
| 0x80099E34 (part 5) | size of the windows on the save screens |

The new code and the letters stand at 0x80080200-0x80081570, in the kanji font, on characters that English does not use. An item has its name twice in 18 bytes each;
all readers go to the first now, so that both fields together hold the English name ([`tools/tables.py`](../tools/tables.py)).

Three ASCII signs are commands of the game (`.` `/` `>`); the letter table keeps them elsewhere, see [`tools/letters.py`](../tools/letters.py).

## 4. Pictures
[`tools/pictures.py`](../tools/pictures.py) draws them from the player's own disc: the Japanese is taken out (the paper behind it is filled in from around it), the English put in, with the picture's own palette and size.
`pictures.py DISC.bin OUT.png [NUMBER …]` shows before and after.

**House plans** ([`tools/plans.py`](../tools/plans.py)): a plan is a drawing, a layer with the names of the rooms, and a table with a box and a leader line for every name. The game wipes the box of a room that you have not
visited, so the boxes must fit the English names. The tool finds a place for each name and writes the table anew.

## 5. Films
Normal PS1 movies, 320 × 240, 15 frames a second. [`tools/film.py`](../tools/film.py) reads and writes the picture code without any library. Only the blocks under the letters are drawn anew; if a frame needs more than
its sectors, it is stored a little coarser. No sector moves, the sound is untouched. Three kinds:
- subtitles from `films.tsv`
- the nine chapter titles, drawn anew with the same wipe, ripple and fade
- the text that scrolls over the opening: the Japanese is taken out line by line, the English scrolls in its place

**Staff roll** ([`tools/credits.py`](../tools/credits.py)): 27 screens of grey pixels that scroll by as one strip. `credits.txt` has one line for each Japanese line.

## 6. Trying things out
- **The developers' chapter menus are still there.** Set variable FF to 1 and FE to 0 (`1410FF00002F100100001410FE00002F10000000`) and go to a map with `CC`: it asks where you want to start.
  Maps: `05` Mill House, `0D` Labyrinth House, `15` Doll House, `1D` Clock House, `23` Last Mansion.
- The next command of the script stands at the address in 0x8008A990. Write other commands there in an emulator and press ○, and the game does them.
- Ending: variable FF = 2, then `F4 12` on disc 3 plays the last films, the staff roll and the save screen.
- 0x8008AB10 = 1 locks the player (it stays locked after a jump out of a scene). 0x8008B0C0: which memos you have. 0x8008A65C: pointer to the visited rooms, one word for each plan.

## 7. Still Japanese, on purpose
- The voices.
- Some signs in the background of films and rooms that nobody has to read.
- Test menus that players never see are in English, but only roughly.
