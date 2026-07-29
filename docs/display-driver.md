# Waveshare E-paper driver investigation

## Current behavior
`display.py` compares the previous and new PIL images and calculates a byte-aligned changed rectangle. It then looks for a driver method named `displayPartialWindow`.
If that method exists, WinkMan can send the cropped changed region. If it does not, WinkMan safely falls back to `displayPartial(full_frame_buffer)`. That still uses the display's partial-refresh waveform, but transfers the entire framebuffer.

## What to inspect on the Pi
First locate the imported driver:
```bash
python - <<'PY'
from eink.waveshare_epd import epd2in13_V4
print(epd2in13_V4.__file__)
PY
```

Open the file around the partial-update methods:
```bash
DRIVER=$(python - <<'PY'
from eink.waveshare_epd import epd2in13_V4
print(epd2in13_V4.__file__)
PY
)
grep -nE 'SetWindow|Partial|0x90|displayPartBaseImage|displayPartial' "$DRIVER"
```
Then print roughly 40 lines around each relevant definition. For example, when `grep` reports line 220:
```bash
nl -ba "$DRIVER" | sed -n '195,255p'
```
Also inspect the panel dimensions, `getbuffer()`, and low-level `send_command()` / `send_data()` helpers.

## The command I'm looking for
Many e-paper controllers use command `0x90` for **Partial Window**. A typical sequence is conceptually:
```text
enter partial mode
set x-start and x-end
set y-start and y-end
select scan/gate direction
send image bytes for that rectangle
trigger partial display refresh
exit partial mode
```
The exact byte order, inclusive/exclusive endpoint rules, x-byte alignment, and whether the panel expects old and new image planes
 are controller-specific. Don't copy a method from another Waveshare model without comparing initialization tables and update commands.

## Information to capture
Paste these sections from the installed `epd2in13_V4.py`:
1. Constants and panel `width` / `height`.
2. `init()` and partial-refresh LUT setup.
3. `displayPartial()`.
4. `displayPartBaseImage()`.
5. Any `SetWindow`, `set_window`, `PartialWindow`, or `0x90` code.
6. `TurnOnDisplayPart()` or equivalent refresh trigger.
7. `getbuffer()`.

Approximately 30–50 lines around each definition is usually enough.

## Intended driver API
The application currently probes for:
```python
displayPartialWindow(buffer, x_start, y_start, x_end, y_end)
```
Coordinates should describe a byte-aligned rectangle in display-image coordinates. Once the driver contract is confirmed, we can either implement that exact method in the Waveshare driver or add a small adapter module within this repository so system-installed vendor files do not need to be edited directly.
The adapter approach is preferable: upgrades cannot silently overwrite the patch, and the modified behavior can be committed and deployed with WinkMan.
