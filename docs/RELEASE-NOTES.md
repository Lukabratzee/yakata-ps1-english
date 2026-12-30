# Nightmare Project: Yakata (PlayStation, 3 discs), English v1.0

*NIGHTMARE PROJECT YAKATA* (ASK, 1998) is a role-playing game about murder mysteries, written by the novelist Yukito Ayatsuji and set in the strange houses of his books. You wake up on the beach of an
island and do not know who you are. In the Blue Mansion people are waiting, and the architect who built it is dead. The way leads from house to house, and into the nightmares of the people who live there,
where you fight. The game only came out in Japan. This patch puts it into English.

## What is in English
- the whole script: about 73,000 words, with items, magic, monsters, menus and save screens on top
- **the films:** subtitles, the text that scrolls over the opening, the nine chapter titles, the staff roll
- the pictures with words: letters, notes, books, a comic, menu buttons, the plans of all houses with the names of the rooms
- a keyboard of Latin letters for the names (up to eight letters)

**Still in Japanese:** the voices.

## Please know
**This translation was made with AI** (Claude, by Anthropic), from the game's own Japanese text. For the films a speech-recognition program wrote down what is said, and that was translated.
No professional translator has checked it, and nobody has played it from beginning to end yet. Some staff names are a best reading of the kanji.
If you find a mistake, please open an issue, if possible with a screenshot. If you would rather write your own translation, everything you need is here (see below).

## How to patch
You need your own copy of the Japanese game, each disc as one `.bin` file (MODE2/2352):

| | size | CRC32 original | CRC32 after patching |
|---|---|---|---|
| disc 1, SLPS-01045 | 665,775,936 bytes | `f071bcde` | `d14a6377` |
| disc 2, SLPS-01046 | 569,005,248 bytes | `d9d4afd0` | `efce0757` |
| disc 3, SLPS-01047 | 702,144,912 bytes | `234dd1d8` | `98a749bb` |

1. Download the three `.xdelta` files below. Each belongs to one disc.
2. Windows: open [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher/releases), choose the `.bin` of the disc, its patch, and apply. Do the same for the other discs.
   Mac or Linux: `xdelta3 -d -s "disc1.bin" yakata-en-v1.0-disc1.xdelta yakata-en-disc1.bin`
3. Next to each new file, make a text file with the same name and the ending `.cue`, for example `yakata-en-disc1.cue`:
   ```
   FILE "yakata-en-disc1.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
4. Open the `.cue` of disc 1 in your emulator. When the game says "Please change to disc 2", change the disc (in DuckStation: System > Change Disc) and press ○.
   Tested in DuckStation; not tested on a real console.

If the patch reports a checksum error, your dump is a different one.
The patches are large (27, 28 and 40 MB) because they carry the film frames that were drawn anew for the subtitles.

**Buttons:** ○ talks, examines and confirms; × goes back; □ opens the menu.

## How it was done
Everything needed to change or improve this is in the repository; no game data is included. The full description, with every address, is [docs/WRITEUP.md](WRITEUP.md). In short:

- **The text** sits inside bytecode scripts. All 160 commands are known now, so a tool takes every script apart and puts it together again with English of any length.
- **The letters:** the game builds all text from cells of 12 pixels. The patch changes the one routine that draws them (0x80047454, hooked at 0x800477DC): a line of English is drawn with letters of different widths
  and then cut into cells, so windows and typing go on as before. The places that counted letters now measure pixels. The new code sits in the kanji font (0x80080200), on characters that English does not need.
- **Longer files** go into 13,500 sectors at the end of the disc that the game never reads.
- **Pictures** are redrawn by a script from your own discs, with their own colours and sizes.
- **Films:** a small PS1 movie encoder draws the subtitles. Only the blocks under the letters are redrawn, no sector moves, and the sound is untouched.

### Improve the translation
The script is in `translation/15.txt` to `76.txt`, films in `films.tsv`, house plans in `plans.txt`, the staff roll in `credits.txt`. Change a line, put your own dumps in `disc/`, run
`tools/build.py`, and you have new discs. The README has the commands. The developers' own chapter menus are still in the game; the write-up says how to open them to test any chapter.

## Licence
Tools and translation: MIT. Letters: Spleen (BSD-2-Clause), Libre Baskerville, Caveat Brush, Roboto Condensed (SIL Open Font License). This is a fan project, not connected with
ASK, TBS, Kadokawa Shoten, RED, Chime or Yukito Ayatsuji. Please buy the original game.
