# MM8BDM Access

An accessibility mod for **Mega Man 8-Bit Deathmatch** (Zandronum).
It is a single PK3 file: `dist/mm8bdm_access.pk3`.

## What the mod does

The mod runs a client-side ACS script. It watches only the local player and
never changes gameplay.

Spoken lines (shown on screen for 3 seconds, and written to the console log
with the tag `MMACC`):

- On map start: "MM8BDM Access ready. Press F1 for status."
- Health changes (by 5 or more, or when health is low): "Health 75."
- Low health, once per drop below 25: "Health low. 20 left."
- Death: "You died."
- Respawn: "Respawned. Health 100."
- Weapon switch: "Weapon <class name>." (the game's internal name, e.g. `MegaBuster`)
- **F1**: "Health 100. Weapon MegaBuster."

Sound cues (work without reading anything):

| Cue | Sound |
| --- | --- |
| ready | two rising notes |
| hit (health went down) | low thud |
| low health | repeated two-tone alarm |
| death | falling tone |
| respawn | rising three-note arpeggio |
| weapon switch | short click pair |

## Install

Copy `dist/mm8bdm_access.pk3` into the `postload` folder of the game
(after the 2026-12 install; Zandronum 3.2+ loads that folder by itself).
Or run:

```
install.bat "C:\path\to\Mega Man 8-Bit Deathmatch"
```

With no argument it uses `%USERPROFILE%\OneDrive\Desktop\Mega Man 8-Bit Deathmatch`.
The launcher and multiplayer stay the same. Remove the PK3 to uninstall.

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

- `accessibility/mm8bdm_access.acs` - the ACS source (monitor + F1 report)
- `accessibility/KEYCONF.txt` - F1 binding to the report script
- `accessibility/SNDINFO.txt`, `accessibility/sounds/` - sound cues
- `accessibility/LOADACS` - library list
- `dist/mm8bdm_access.pk3` - built mod

## Status and limits

Verified in single player on Zandronum 3.3-alpha r260925 with MM8BDM v6c:
the PK3 loads from `postload`, the monitor runs, and it logs
"MM8BDM Access ready. Press F1 for status."

Not checked in a live game yet:
- health change, low health, death, respawn and weapon switch announcements
- the sound cues
- the F1 key

Not covered yet:
- Zandronum has no built-in text-to-speech, so the mod uses sound cues and
  on-screen text only.
- Menus and map select are engine menus and are not announced.
- Enemy direction, ammo counts, pickups, chat and scoreboard are not covered.
