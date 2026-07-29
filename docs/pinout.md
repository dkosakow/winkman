# Hardware pinout
Pin numbers in the application are **BCM GPIO numbers**, not physical header numbers:
https://pinout.xyz/

## Confirmed controls
All buttons use the Pi's internal pull-up resistor. Wire one side of each switch to the listed GPIO and the other side to ground.
| Function | BCM GPIO | Physical pin | Notes |
|---|---:|---:|---|
| Encoder A / CLK | GPIO23 | 16 | Rotation input |
| Encoder B / DT | GPIO27 | 13 | Rotation input |
| Encoder switch | GPIO22 | 15 | Click / hold |
| Back button | GPIO5 | 29 | Short, double, and hold gestures |
| Play button | GPIO6 | 31 | Short, double, and hold gestures |
| Forward button | GPIO13 | 33 | Short and hold/repeat gestures |
| Button/encoder common | GND | 6, 9, 14, 20, 25, 30, 34, or 39 | Any convenient ground |

Encoder was using GPIO17, but I moved it since the Waveshare uses it for display reset "RES".

## Waveshare 2.13-inch V4 e-paper
The project imports `eink.waveshare_epd.epd2in13_V4`. The normal Waveshare Raspberry Pi configuration uses the following SPI wiring.
To verify these values against the installed `epdconfig.py` before soldering a final board.
| Display signal | BCM GPIO / supply | Physical pin |
|---|---:|---:|
| VCC | 3.3 V | 1 or 17 |
| GND | GND | any ground |
| DIN / MOSI | GPIO10 | 19 |
| CLK / SCLK | GPIO11 | 23 |
| CS | GPIO8 / CE0 | 24 |
| DC | GPIO25 | 22 |
| RST | GPIO17 | 11 |
| BUSY | GPIO24 | 18 |

SPI must be enabled on the Pi.

## PCM5102 I²S DAC — planned/typical wiring

These pins are not currently declared in the Python source; Linux's I²S overlay owns them. Treat this table as the intended standard mapping and confirm it against the chosen overlay and board labels.

| DAC signal | BCM GPIO / supply | Physical pin |
|---|---:|---:|
| VIN | 5 V or board-supported supply | 2 or 4 |
| GND | GND | any ground |
| BCK | GPIO18 / PCM_CLK | 12 |
| LCK / LRCK / WS | GPIO19 / PCM_FS | 35 |
| DIN | GPIO21 / PCM_DOUT | 40 |
| SCK | Usually not connected | — |

Some PCM5102 boards require hardware strap pins such as XSMT, FMT, FLT, and DEMP to be set. Follow the markings and documentation for the exact breakout.

## UPS / INA219 battery monitor — planned

The UPS HAT normally occupies the Pi's I²C bus for the INA219 monitor:

| Signal | BCM GPIO / supply | Physical pin |
|---|---:|---:|
| SDA | GPIO2 / SDA1 | 3 |
| SCL | GPIO3 / SCL1 | 5 |
| 3.3 V / 5 V | HAT-specific | board-specific |
| GND | GND | board-specific |

Confirm the HAT's power-path wiring and INA219 I²C address before integrating battery reporting.

## Reserved / collision notes

- GPIO17: e-paper reset; do not return the encoder to this pin.
- GPIO8, 10, 11, 17, 24, 25: expected e-paper interface.
- GPIO18, 19, 21: expected I²S audio interface.
- GPIO2 and GPIO3: expected I²C battery monitor.
- The current button/encoder assignments do not overlap those interfaces.
