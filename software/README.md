# ft2232h_prog.py

A host-side SPI NOR flash (25xx) and I2C EEPROM (24xx) programmer for this board.
The FT2232H runs no user firmware. This script drives its MPSSE engine through
[pyftdi](https://eblot.github.io/pyftdi/) (`pip install pyftdi`). On Linux, add
a udev rule for `0403:6010` so you don't need root.

Run `./ft2232h_prog.py pinout` (or `pinout spi` / `pinout i2c`, with
`--port A|B`) for a top-view map of the board. It highlights the header pins,
switches and power pins to use, then prints a wiring checklist. Every
`spi`/`i2c` command also prints a one-line wiring reminder before it runs.

`--port A` uses **J3 (AOUT)** and `--port B` uses **J4 (BOUT)**. The two channels
are independent, so you can run two copies at once, one per port.

## Direct wiring (3.3 V targets)

| J3/J4 pin | Signal | SPI flash   | I2C EEPROM |
|-----------|--------|-------------|------------|
| 1         | xD0    | SCK (6)     | SCL        |
| 2         | xD1    | DI/MOSI (5) | SDA        |
| 3         | xD2    | DO/MISO (2) | SDA        |
| 4         | xD3    | CS# (1)     |            |
| 5         | xD4    | WP# (3)*    |            |
| 6         | xD5    | HOLD# (7)*  |            |

\* Tie WP# and HOLD# to VCC, or pass `--drive-wp-hold` so the script drives them high.

**I2C:** on SW5 (port A) or SW6 (port B), turn on all three switches: the
SCL pull-up, the SDA pull-up and the xD1–xD2 bridge. The pull-ups go to VVAR,
so set SW1 to 3.3 V. pyftdi only releases SDA during ACK and read bits. The
rest of the time the FT2232H drives both lines push-pull at 3.3 V, so direct
I2C is for 3.3 V parts only.

## Through the level shifters (1.8 / 2.5 / 3.3 / 5 V SPI)

Use SW1 to pick VVAR. **Turn on only one SW1 switch.** Then set SW3 (ISOLATE)
to enable the shifters (~OE low).

- U6 (J5 pins 1–8 → J6 pins 1–8): set DIR1 high (A→B). Jumper SCK, MOSI, CS#,
  WP# and HOLD# from J3/J4 into J5 pins 1–8, and connect the target to J6 pins 1–8.
- U7 (J6 pins 9–16 → J5 pins 9–16): set DIR2 low (B→A). Connect the target's
  MISO to a J6 pin from 9 to 16, and jumper the matching J5 pin to xD2.

The 8T245 is one-way per chip, so **I2C cannot go through the shifters**.

## Usage

```
./ft2232h_prog.py spi id
./ft2232h_prog.py spi dump backup.bin
./ft2232h_prog.py spi flash new.bin --verify      # only erases/programs what changed
./ft2232h_prog.py spi verify new.bin
./ft2232h_prog.py --port B spi flash fw.bin --offset 0x10000 --freq 15m
./ft2232h_prog.py spi erase                       # whole chip, asks first

./ft2232h_prog.py i2c scan
./ft2232h_prog.py i2c dump  --chip 24c256 eeprom.bin
./ft2232h_prog.py i2c flash --chip 24c02 --addr 0x51 cfg.bin --verify
```

- **Chip size:** detected from SFDP, falling back to the JEDEC ID. You can
  override it with `--size`.
- **Chips over 16 MB:** use the 4-byte-address opcodes.
- **Protection bits:** block-protect bits are cleared automatically before a
  flash or erase.
- **Write-protected EEPROMs:** if an EEPROM never finishes its write cycle,
  check that its WP pin is tied low.
- **Two identical boards:** select one with
  `--device ftdi://ftdi:2232h:<serial>`.
