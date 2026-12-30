# Nightmare Project: Yakata (PS1, 3 discs, SLPS-01045 / 01046 / 01047): status

**English on all three discs: text, pictures, films. Released as v1.0 on 30 December 2026.** How it works: [WRITEUP.md](WRITEUP.md).

## Discs
| disc | size | CRC32 |
|---|---|---|
| 1, SLPS-01045 | 665,775,936 | `f071bcde` |
| 2, SLPS-01046 | 569,005,248 | `d9d4afd0` |
| 3, SLPS-01047 | 702,144,912 | `234dd1d8` |

## Done
- whole script (about 73,000 words), items, magic, monsters, memos, menus, save screens, Latin keyboard for names
- pictures: menu buttons, status signs, letters, notes, books, comic, manuscript; 19 house plans with 105 room names; legend of the Nightmare World maps
- films: scrolling opening text, nine chapter titles, about 180 subtitles; staff roll

## Checked
- The build reports nothing untranslated and nothing that does not fit.
- `film.py DISC.bin N` rebuilds frames of the original bit for bit.
- Headless emulator: 16 runs that play by themselves from different chapters on all discs, all still running at the end; notebook, gear, shops, house plans, the complete ending with staff roll.
- DuckStation: start of the game, story, menus, loading a save, changing discs (right and wrong disc).

## Known issues
- Nobody has played it from beginning to end.
- Readings of little-known names in the staff roll are guesses.
- Titles of saved games have room for 11 letters ("9 The Last" = The Last Mansion).
- Status signs in battle have two letters (Po poison, Pa paralysis …).
- The small panel on the save screens shows the HP of the person before as the first number; the Japanese game does that too.
- On a house plan the title can lie over a room name until you scroll.
