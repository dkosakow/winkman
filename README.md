# WinkMan

**A tactile, offline music player built on Raspberry Pi, MPD, button and rotary encoder controls, and an e-ink display.**
## Design philosophy

There are no notifications or unnecessary anything. This is a purpose-built device for myself and mine :). There's not even a "Now Playing" screen. Playback information and interaction is known by the user and the user is required to learn the simple device's controls: short press, long press, double press, and scrolling are the only options.

### Tactile before graphical
The rotary encoder and three buttons are the primary interface.

### Stable ownership
Each layer has one job:
GPIO / Keyboard → Command → Controller → Browser → Player → Display
- **Input** translates physical gestures into commands.
- **Controller** decides what a command means in the current mode.
- **Browser** owns navigation, frames, selection, and pagination.
- **Player** owns MPD playback and podcast progress.
- **State** exposes display-ready playback and hardware state.
- **Display** composes pixels and manages e-ink refresh behavior.

### E-ink should behave like e-ink
Unchanged frames are skipped. Partial refreshes are used between periodic base refreshes. Visible elapsed time is intentionally slower than internal playback state. The goal is a calm, legible interface without unnecessary panel updates or ghosting.

### Graceful beginnings and endings
Before exit, WinkMan saves podcast progress, pauses playback (only if it was playing something), draws the sleepy face, releases GPIO, and disconnects from MPD.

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

Volume mode is indicated by inverting the speaker and volume number in the footer. Other footer information continues to update normally.

## Repository layout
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

## Development model
Windows PC                         Raspberry Pi
──────────                         ────────────
VS Code / Git  ── Ethernet/SSH ──> deployed source
                                         │
                                      MPD + GPIO
                                         │
                                    python main.py
Edit and commit on the PC. Deploy tracked files with:

.\scripts\deploy.ps1

Then connect with ordinary SSH and use `tmux` for running and logs. This avoids the memory and swap load of VS Code Remote-SSH on a 1 GB Pi. (kept crashing ssh)

See [docs/development.md](docs/development.md) for setup and [docs/pinout.md](docs/pinout.md) for wiring.

## Status
v0.1 Winkman is a usable music player and podcast player though hooked up to life support and immobile

v0.3 WinkMan is an active prototype. The current display driver supports partial-refresh waveforms over a full framebuffer. True rectangular window updates are under investigation; see [docs/display-driver.md](docs/display-driver.md).

Future Updates:
- Winkman desktop software for uploading, reoganizing, and deleting music to/from the device.
- Larger Battery (requires adapter)
- Partial screen refresh completion
- UPS hat and battery.
- Pi zero w2 migration.
- Potentially a companion app for phone. 
- 3D printed enclosure. 
- printed PCB to replace majority of wiring. 
