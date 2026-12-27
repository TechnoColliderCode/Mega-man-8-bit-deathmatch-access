# MM8BDM Access

An accessibility mod for **Mega Man 8-Bit Deathmatch** (Zandronum) that speaks
game state through **NVDA**.

It has two parts:

1. `dist/mm8bdm_access.pk3` — an ACS mod (client-side) that writes plain text
   lines starting with `MMACC ` into the Zandronum log, and plays sound cues.
2. `reader/mm8bdm_reader.py` — a small Windows program that watches that log
   file and speaks the `MMACC` lines with NVDA.

## What it announces (v0.1)

- When a map starts: "MM8BDM Access ready. Press F1 for status."
- Health changes (by 5 or more, or when health is low): "Health 75."
- Low health warning once per drop below 25: "Health low. 20 left." plus a beeping alarm.
- Death: "You died." plus a falling tone.
- Respawn: "Respawned. Health 100." plus a rising tone.
- Weapon switch: "Weapon <class name>." plus a click. (The name is the
  game's internal class name, e.g. `MegaBuster`.)
- **F1** at any time: "Health 100. Weapon MegaBuster."

Sound cues (no speech needed):

| Cue | Sound |
| --- | --- |
| ready | two rising notes |
| hit (health went down) | low thud |
| low health | repeated two-tone alarm |
| death | falling tone |
| respawn | rising three-note arpeggio |
| weapon switch | short click pair |

Only the local player is watched. The mod does not change gameplay.

## Install

Requirements: Windows, Python 3, NVDA running.

Run from a checkout of this repository:

```
install.bat "C:\path\to\Mega Man 8-Bit Deathmatch"
```

With no argument it uses `%USERPROFILE%\OneDrive\Desktop\Mega Man 8-Bit Deathmatch`.
It copies:

- `dist/mm8bdm_access.pk3` -> `<game>\postload\` (loaded automatically by Zandronum 3.2+)
- `accessibility/autoexec.cfg` -> `<game>\autoexec.cfg` (sets `logfile "access_log.log"`)
- `reader\*` -> `<game>\access_reader\`

If you already have an `autoexec.cfg` in the game folder, keep your own lines
and add `logfile "access_log.log"` to it.

## Use

1. Start NVDA.
2. Start the game (the normal MM8BDM launcher is fine).
3. Run `<game>\access_reader\start_reader.bat` (or `python access_reader\mm8bdm_reader.py`).
4. Play. F1 reads health and weapon.

Reader options:

```
python mm8bdm_reader.py [--dir GAME_FOLDER] [--file LOGFILE] [--print] [--no-speak]
--print     also print spoken lines in the console window
--no-speak  do not talk (for testing)
```

The reader finds the newest `access_log*.log` in the game folder. Zandronum
adds a date/time suffix to the log name and starts a new file on each run;
the reader follows the newest one.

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

## Status and limits

Verified in single player on Zandronum 3.3-alpha r260925 with MM8BDM v6c:

- the PK3 loads from `postload`, the ACS monitor runs and logs the startup line
- health/death/respawn/weapon monitoring, sound cues and F1 were not observed
  in a live test with a real death or damage yet
- The NVDA speech call was tested directly (nvdaController_testIfRunning,
  cancelSpeech and speakText all returned 0 with NVDA 2026.1.1 running), and
  the reader parsed the live log with `--print --no-speak`. The full reader
  process speaking out loud during play was not listened to yet.

Not covered yet:

- Menus and map select are not spoken (they are engine menus, not ACS).
- Online games: the log file is local, so `Log()` lines from a client may not
  reach it on a remote server. This needs testing on a server.
- Enemy direction / radar, weapon ammo counts, pickups, chat and scoreboard
  are not announced yet.
