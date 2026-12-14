# Getting started

> [!CAUTION]
> **5 V ONLY. Do not plug in a 9 V, 12 V, 19 V laptop or any higher-voltage adapter.**
> **This board has no over-voltage cut-off and no reverse-polarity protection.** A higher voltage will damage the ESP32 and the charger chips, and may damage the batteries. **Lithium cells can catch fire.**
> **Use a 5 V, 2–3 A, 5.5 × 2.1 mm centre-positive adapter, and check the label before plugging in.** Many barrel-jack adapters look identical but are 9 V or 12 V. If you are not sure, measure the adapter with a multimeter first.

This page explains what the Jojo 6-Channel 18650 Charger (barrel-jack version) is, what you need to build one, and how the pieces fit together. If you have never ordered a circuit board before, don't worry: every step is explained in the other guides.

![Board render](images/ESP32_6ch_charger_isometric.png)

## What is it?

It is a circuit board (a PCB) that charges **up to six 18650 lithium-ion cells at the same time**. Each cell has its own charger chip, so cells do not affect each other.

- A small **ESP32-C3 Super Mini** computer board watches every cell's voltage.
- A tiny **OLED screen** shows all six voltages at once.
- Two **buttons** (SELECT and SET) let you choose how full each cell gets charged.
- The board makes its own **Wi-Fi network** with a web page you can open on a phone to see the cells and change settings. No internet is needed.
- Power comes from a **5 V DC supply with a barrel plug** (5.5 × 2.1 mm, centre positive). A PTC fuse and a TVS diode guard the input.

> **Which version do you have?** There is also a [USB-C version](https://github.com/jojo90123/jojo-6ch-18650-charger) of this board with an over-voltage cut-off chip. This repository is the barrel-jack version.

All design files are in this repository, so you can order the board, change it, or learn from it. It is open source under the MIT license.

> **Project status:** the documentation is written from the KiCad project, the manufacturing files and the firmware in this repository. No build or bench-test results are published yet. Treat the board as a new, community-testable design: test it with one cell, watch it while it charges, and read [safety.md](safety.md) first.

## What you need

### To order the board
- A free [JLCPCB](https://jlcpcb.com) account (any PCB maker that accepts Gerber files also works, but the assembly files here are made for JLCPCB). See [ordering-pcb.md](ordering-pcb.md).

### Parts you add yourself
The factory can solder all of the small surface-mount parts. You supply and solder these by hand (full list in [bill-of-materials.md](bill-of-materials.md)):

| Part | Qty |
|---|---|
| DC-005 barrel jack, 5.5 × 2.1 mm, right-angle, 3 pins, rated 2 A or more (see [the DC jack notes](bill-of-materials.md#the-dc-jack-j1)) | 1 |
| PTC resettable fuse, 2.5 A hold / 5 A trip, 5.1 mm lead spacing (F1) | 1 |
| ESP32-C3 Super Mini module | 1 |
| 0.96" SSD1306 OLED module, 4-pin I2C, **128×64** | 1 |
| 1×4 2.54 mm header or socket for the OLED (J_OLED) | 1 |
| 5.00 mm pitch 2-position screw terminals (one per channel) | 6 |
| 6×6 mm through-hole tactile buttons | 2 |
| 220 µF 16 V radial electrolytic capacitor (6.3 mm wide, 2.5 mm lead spacing) | 1 |
| 10 µF radial ceramic capacitors, 5.08 mm lead spacing | 3 |
| M3 screws or standoffs (optional but recommended) | 4 |

### Tools
- A temperature-controlled soldering iron with a fine tip, solder and flux
- Tweezers and a magnifier
- A multimeter (you need this for the first power-up checks)
- A computer with a USB-C data cable (to program the ESP32)
- A **5 V DC power supply with a 5.5 × 2.1 mm centre-positive barrel plug, rated 2 A or more**
- 18650 lithium-ion cells, preferably ones you trust (see [safety.md](safety.md))
- Short wires to connect a cell to each screw terminal, or a holder with leads

## The build in five steps

1. **Order the board** with assembly from JLCPCB → [ordering-pcb.md](ordering-pcb.md)
2. **Solder the remaining parts** by hand → [assembly-guide.md](assembly-guide.md)
3. **Check power with a multimeter** before inserting any cells → [assembly-guide.md](assembly-guide.md#first-power-up-checks)
4. **Flash the firmware** onto the ESP32-C3 → [firmware.md](firmware.md)
5. **Charge your first cell** → [using-the-charger.md](using-the-charger.md)

## Quick specs

| | |
|---|---|
| Channels | 6, independent |
| Charge chips | 6 × TP4056 |
| Charge current | about 300 mA per cell (3.9 kΩ PROG resistor on each chip) |
| Stop voltage | 3.5 V to 4.2 V per cell, in 0.1 V steps (default 4.2 V) |
| Input | DC-005 barrel jack, **5 V only**, centre positive |
| Input protection | PTC fuse (2.5 A hold / 5 A trip) and SMBJ5.0A TVS diode. No over-voltage cut-off. |
| Brain | ESP32-C3 Super Mini |
| Display | 0.96" SSD1306 OLED (I2C 0x3C) |
| Wi-Fi | Access point **Jojo-Charger**, page at http://192.168.4.1/ |
| Board | 74 × 98 mm, 2 layers, 1.6 mm thick, four M3 mounting holes |

## Where to go next

- Curious how it works? [design-notes.md](design-notes.md)
- Something went wrong? [troubleshooting.md](troubleshooting.md) and [faq.md](faq.md)
- Back to the [project home page](../README.md)
