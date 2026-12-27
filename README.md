# MM8BDM Access

An accessibility mod for **Mega Man 8-Bit Deathmatch** (Zandronum) for NVDA users.

- The mod is one PK3: `dist/mm8bdm_access.pk3`. It watches the local player,
  plays sound cues, and writes text lines (tag `MMACC`) into the Zandronum log.
- `reader/mm8bdm_reader.py` is the small NVDA bridge. It reads those lines
  from the log and speaks them with NVDA. Zandronum cannot talk to NVDA
  directly, so the bridge is needed for speech.

## What it says (v0.1)

- Map start: "MM8BDM Access ready. Press F1 for status."
- Health changes (by 5 or more, or when health is low): "Health 75."
- Low health, once per drop below 25: "Health low. 20 left."
- Death: "You died."
- Respawn: "Respawned. Health 100."
- Weapon switch: "Weapon <class name>." (the game's internal name, e.g. `MegaBuster`)
- **F1**: "Health 100. Weapon MegaBuster."

Sound cues (work without speech):

| Cue | Sound |
| --- | --- |
| ready | two rising notes |
| hit (health went down) | low thud |
| low health | repeated two-tone alarm |
| death | falling tone |
| respawn | rising three-note arpeggio |
| weapon switch | short click pair |

## Menu reading

The mod cannot read the game menus itself, so the bridge reads them from the
screen. It takes a picture of the game window, reads the text with the OCR
that is built into Windows, and speaks it with NVDA.

- List menus (title menu, single player, multiplayer, player setup, pause
  menu, ...): the selected item and its position, for example
  "MULTIPLAYER. 2 of 5." The bridge only looks at the title screen and after
  Escape is pressed in a game. It does not look during play.
- Option menus (settings, controller settings, ...): the selected option,
  for example "Enable XInput controllers: Yes" or "Z Axis: Turning".
- The bridge needs Pillow and numpy: `pip install pillow numpy`.

## Install

Run from a checkout of this repository:

```
install.bat "C:\path\to\Mega Man 8-Bit Deathmatch"
```

With no argument it uses `%USERPROFILE%\OneDrive\Desktop\Mega Man 8-Bit Deathmatch`.
It copies:

- `dist/mm8bdm_access.pk3` to `<game>\postload\` (Zandronum 3.2+ loads it by itself)
- `accessibility/autoexec.cfg` to `<game>\autoexec.cfg` (sets `logfile "access_log.log"`)
- `reader\*` to `<game>\access_reader\`

If you already have an `autoexec.cfg` in the game folder, keep your own lines
and add `logfile "access_log.log"` to it.

## Use

1. Start NVDA.
2. Start the game (the normal MM8BDM launcher is fine).
3. Run `<game>\access_reader\start_reader.bat`.
4. Play. Press F1 to hear health and weapon.

The reader follows the newest `access_log*.log` in the game folder. Zandronum
adds a date/time suffix to the name and starts a new file on each run.

Reader options:

```
python mm8bdm_reader.py [--dir GAME_FOLDER] [--file LOGFILE] [--print] [--no-speak] [--no-menu]
--print     also print spoken lines in the console window
--no-speak  do not talk (for testing)
--no-menu   do not read menus
```

## Build from source

`build.py` compiles `accessibility/mm8bdm_access.acs` with the Zandronum ACC
compiler and packs `dist/mm8bdm_access.pk3`.

```
set ACC=C:\path\to\acc.exe
python tools\make_sounds.py
python build.py
```

`acc.exe` must come with the Zandronum `zdefs.acs` and `zspecial.acs`
(https://foss.heptapod.net/zandronum/acc). The ACS library lump name is
`mmacc` (short names only); `LOADACS` lists it.

Files:

- `accessibility/mm8bdm_access.acs` - ACS source (monitor + F1 report)
- `accessibility/KEYCONF.txt` - F1 alias (the bind is in `autoexec.cfg`)
- `accessibility/SNDINFO.txt`, `accessibility/sounds/` - sound cues
- `accessibility/LOADACS` - library list
- `accessibility/autoexec.cfg` - log file setting
- `dist/mm8bdm_access.pk3` - built mod
- `reader/` - NVDA bridge (Python + NVDA client DLL) and menu reader
  (`menu_reader.py`, `menu_ocr.ps1`)
- `play_with_nvda.bat` - starts the bridge and the MM8BDM launcher
- `install.bat` - copies everything into the game folder

## Status and limits

Verified in single player on Zandronum 3.3-alpha r260925 with MM8BDM v6c:
the PK3 loads from `postload`, the monitor runs, the log line
"MM8BDM Access ready. Press F1 for status." is written, and the bridge reads
it and passes it to NVDA. The NVDA calls returned success with NVDA 2026.1.1
running.

Checked in a live game (single player, training map, windowed):
- health change, low health, death, respawn and weapon switch announcements
- the F1 key (health and weapon report)
- menu reading on the title menu (arrows, Enter, sub menus) and on option
  menus after Escape

Not checked in a live game yet:
- the sound cues

Not covered yet:
- The OCR sometimes misreads the pixel font (for example "XInput" becomes
  "*Input"). Fixes for the most common words are in `menu_reader.py`.
- Some option menus only speak the selected option, not its position in the
  list.
- Online games: the log is local, so client lines may not reach it on a
  remote server. This needs testing on a server.
- Enemy direction, ammo counts, pickups, chat and scoreboard are not covered.
