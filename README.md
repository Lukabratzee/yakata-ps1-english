# NIGHTMARE PROJECT YAKATA (ナイトメア・プロジェクト YAKATA) — PS1 English translation

PlayStation, 3 discs, ASK, 1998, serials **SLPS-01045**, **SLPS-01046** and **SLPS-01047** (NTSC-J).

A role-playing game about murder mysteries: the "House" novels of Yukito Ayatsuji, who wrote its story himself. You wake up on the beach of an island and do not know who you are.
In the Blue Mansion people are waiting, a letter invited you, and the house was built by an architect who is dead. From there the way leads into the Mill House, the Labyrinth House, the Doll House and the
Clock House, and into the nightmares of the people who live there, where you fight.

This patch translates **all text, the pictures with text, and the films** (subtitles, chapter titles, staff roll). The voices stay Japanese.

## Playing it
You need your own dump of all three discs, each as one `.bin` file (sizes and checksums: [release notes](docs/RELEASE-NOTES.md)).

1. Download the three `.xdelta` files from the [releases](https://github.com/Lukabratzee/yakata-ps1-english/releases).
2. Apply each to its `.bin`, with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher), xdelta UI, or
   `xdelta3 -d -s "disc1.bin" yakata-en-v1.0-disc1.xdelta "yakata-en-disc1.bin"`
3. Put this into a text file `yakata-en-disc1.cue` next to it, the same for discs 2 and 3, and open the first in the emulator:
   ```
   FILE "yakata-en-disc1.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```

**Buttons:** ○ talks, examines and confirms; × goes back; □ opens the menu.

## Making it better
Everything is here, and no game data is. The English is in plain text files:

| file | what |
|---|---|
| [`translation/15.txt` … `76.txt`](translation) | the script, one file per part of the story: `number English` |
| [`items.txt`, `magic.txt`, `monsters.txt`, `memos.txt`, `people.txt`](translation) | names and descriptions |
| [`translation/program.txt`](translation/program.txt) | menus and messages of the program |
| [`translation/plans.txt`](translation/plans.txt) | the house plans of the Map screen |
| [`translation/films.tsv`](translation/films.tsv) | subtitles of the films: film, from, to, English |
| [`translation/credits.txt`](translation/credits.txt) | staff roll |
| [`tools/pictures.py`](tools/pictures.py) | the words in the pictures (letters, notes, books, menu buttons) |

Change a line, build, play:
```
python3 -m venv .venv && .venv/bin/pip install pillow
mkdir -p disc work build                                                      # put your dumps in disc/
.venv/bin/python tools/text.py disc/jp1.bin disc/jp2.bin disc/jp3.bin work/jp   # the Japanese with the same numbers
.venv/bin/python tools/build.py disc/jp1.bin disc/jp2.bin disc/jp3.bin build    # the English discs and their .cue files (films: some minutes the first time)
```
The build breaks lines by itself and says so if something does not fit. How the game works, where the texts are and where the patch hooks in:
**[docs/WRITEUP.md](docs/WRITEUP.md)**. State of things and known issues: [docs/STATUS.md](docs/STATUS.md).

## About the translation
Made with Claude (Anthropic's AI model): the script was translated from the Japanese text, the films from a transcript that a speech-recognition program (Whisper) wrote.
No professional translator has read it. Corrections are very welcome: open an issue or a pull request.

## Credits
- Game: ASK, TBS, Kadokawa Shoten, RED, Chime; story by Yukito Ayatsuji. All rights to the game are theirs.
- Letters in the game: [Spleen](https://github.com/fcambus/spleen) by Frederic Cambus (BSD-2-Clause).
- Letters in pictures and films: Libre Baskerville, Caveat Brush, Roboto Condensed (SIL Open Font License).
