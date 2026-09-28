# WinkMan

**A tactile, offline music player built on Raspberry Pi, MPD, button and rotary encoder controls, and an e-ink display.**
## Design philosophy

This is a purpose-built, minimalist device made to my own tastes :). Modify it as you see fit. I wanted an excuse to get some experience working with eink screens, and I wanted to make an mp3 player. Thus, Winkman was born.
Partial refreshes are used between periodic fullscreen refreshes. Visible elapsed time is intentionally slower than internal playback state. The goal is a calm, legible interface without unnecessary panel updates or ghosting.

## Getting Started
tbd

## Current controls
| Control | Gesture | Action |
|---|---|---|
| Encoder | clockwise / counter-clockwise | move down / up; adjust volume in volume mode |
| Encoder | short press | select; exit volume mode |
| Encoder | hold | enter volume mode |
| Back | short press | browser back |
| Back | double press | mute / unmute |
| Back | hold / repeat | previous or podcast rewind |
| Play | short press | play / pause |
| Play | double press | toggle shuffle |
| Play | hold | restart highlighted podcast |
| Forward | short press | page down |
| Forward | hold / repeat | next or podcast fast-forward |

## Repository layout (editable in command.py, controller.py, and input.py)
browser.py       Browser stack, frames, selection, pagination
command.py       Command enum
controller.py    Command interpretation and UI mode
input.py         GPIO buttons and rotary encoder
library.py       MPD library browsing
main.py          Application lifecycle and main loop
mpdClient.py     Recoverable MPD connection wrapper
player.py        Playback and podcast progress
state.py         Display-ready application state
display.py       Rendering, face animation, and refresh policy
scripts/         Local-to-Pi development helpers
docs/            Architecture, hardware, and driver notes

## Tools used in Development
Windows PC                         Raspberry Pi
──────────                         ────────────
VS Code / Git  → WinSCP     →         deployed

See [docs/development.md](docs/development.md) for setup and [docs/pinout.md](docs/pinout.md) for wiring.

## Status
v0.1 Winkman is a usable music player and podcast player though hooked up to life support and immobile

v0.3 WinkMan is an active prototype. The current display driver supports partial-refresh waveforms over a full framebuffer. True rectangular window updates are under investigation; see [docs/display-driver.md](docs/display-driver.md).

;)

Future Updates:
- Winkman desktop software for uploading, reoganizing, and deleting music to/from the device.
- Bluetooth functioning
- Headphone Jack added to pi zero and functioning
- Larger Battery (requires adapter)
- Partial screen refresh completion
- 3D printed enclosure. 
- printed PCB to replace majority of wiring. 
