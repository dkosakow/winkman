# Architecture

## Data and control flow

```text
Physical input / keyboard
          │
          ▼
       Command
          │
          ▼
      Controller ───────────────┐
          │                     │
          ▼                     ▼
       Browser                Player ── MPD
          │                     │
          └──────────┬──────────┘
                     ▼
                   State
                     │
                     ▼
                  Display
```

## Layer responsibilities

### `command.py`
Contains input events only so hardware gesture (button debounce, etc) timing does not leak into the controller.

### `input.py`
Owns GPIO Zero objects, debounce, hold timing, repeat timing, and multi-click interpretation. GPIO callbacks send commands and request a redraw; they do not perform e-ink I/O directly.

### `controller.py`
Interprets commands based on mode. The two current modes are navigation and volume. It coordinates Browser and Player without owning their data.

### `browser.py`
Owns navigation state: frame stack, item lists, current selection, visible rows, and pagination. Display code consumes only its public API.

### `player.py`
Owns MPD playback behavior, podcast detection, seeking, volume, shuffle, and persistent podcast position.

### `state.py`
Converts Player/MPD responses into stable, display-ready fields and formatting helpers.

### `display.py`
Composes the header, browser body, and footer. It owns hover pagination, face animations, frame comparison, refresh cadence, and panel sleep.

### `main.py`
Owns process lifecycle and ordering: connect, construct, animate startup, poll, update state, render, prepare shutdown, draw sleep face, release resources, and disconnect.

## Cadence
- Main loop / input opportunity: approximately 5 Hz (`0.20 s` sleep) dependent upon function (some events have higher priority and refresh more or less often)
- MPD state refresh: 1 Hz with quantized screen refresh to reduce eink churn.
- Battery polling target: 1min when hardware support is added.
- Full/base refresh: on demand (manual)

## Shutdown path
1. Save podcast progress whenever the loaded media is a podcast.
2. Pause MPD only when its state is `play`.
3. Draw shutdown screen as panel's powered-off image.
4. Release GPIO callbacks and timers.
5. Put the e-ink panel to sleep.
6. Restore terminal settings when keyboard mode was active.
7. Disconnect MPD.
8. Exit Python.

Linux poweroff is intentionally separate until application shutdown is proven reliable.
