<h1 align="center">Jojo 6-Channel 18650 Charger: Barrel Jack Version</h1>

> [!CAUTION]
> **5 V ONLY. Do not plug in a 9 V, 12 V, 19 V laptop or any higher-voltage adapter.**
> **This board has no over-voltage cut-off and no reverse-polarity protection.** A higher voltage will damage the ESP32 and the charger chips, and may damage the batteries. **Lithium cells can catch fire.**
> **Use a 5 V, 2–3 A, 5.5 × 2.1 mm centre-positive adapter, and check the label before plugging in.** Many barrel-jack adapters look identical but are 9 V or 12 V. If you are not sure, measure the adapter with a multimeter first.

<p align="center">
An open-source board that charges <b>six 18650 lithium-ion cells at once</b>, with an ESP32-C3, an OLED and its own Wi-Fi dashboard. This edition is powered through a <b>DC barrel jack (5 V)</b>.
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green.svg"></a>
  <img alt="Designed in KiCad 9" src="https://img.shields.io/badge/KiCad-9-blue.svg">
  <img alt="ESP32-C3" src="https://img.shields.io/badge/ESP32--C3-Super%20Mini-red.svg">
  <img alt="Open source hardware" src="https://img.shields.io/badge/hardware-open%20source-brightgreen.svg">
</p>

> **Two versions of this charger exist.** Same 74 × 98 mm board, same six channels, same firmware. Only the power input differs.
>
> | Version | Power input | Repository |
> |---|---|---|
> | **Barrel jack** (this repository) | DC-005 barrel jack, 5 V, with a PTC fuse and a 5 V TVS diode | you are here |
> | **USB-C** | USB-C, 5 V only, behind a TI TPS259470A eFuse with over-voltage cut-off | [jojo-6ch-18650-charger](https://github.com/jojo90123/jojo-6ch-18650-charger) |
>
> The USB-C version is the newer revision. It replaced the barrel jack, PTC fuse and TVS diode with USB-C and an active over-voltage cut-off. Pick the one that matches the power supply you have.

![Board render](docs/images/ESP32_6ch_charger_isometric.png)

## What is it?

A 74 × 98 mm circuit board with six independent charge channels. Drop a cell on any channel and it starts charging by itself. An OLED shows all six voltages at a glance, two buttons set how full each cell charges, and a Wi-Fi web page on your phone shows live voltage, percentage and status for every cell. No internet needed.

It is made to be **beginner friendly**: the factory solders the tiny parts, you hand-solder a handful of big ones, and the guides below walk you through every step.

> **Project status:** the design files for this barrel-jack revision are released as they were when the design was finished and reviewed (KiCad design check: 0 errors, 0 unconnected pads). The docs are written from the KiCad project, manufacturing files and firmware in this repository. **No build or bench-test results are published yet**, so test with one cell first and read [safety](docs/safety.md).

## Features

- **6 independent TP4056 charge channels**, about **300 mA per cell**, each on its own screw terminal
- **Charging starts automatically** when a cell is connected
- **Per-cell stop voltage** from 3.5 V to 4.2 V in 0.1 V steps, set with the SELECT / SET buttons or on the web page (saved in flash)
- **0.96" OLED** showing all six cell voltages at once
- **Wi-Fi access point** (`Jojo-Charger`) with a live web dashboard at `http://192.168.4.1/`: voltage, estimated percentage, status, stop voltage and calibration
- **Serial commands** for status, stop voltage and calibration
- **Reverse-cell protection** on every channel (AO3401A P-FET + MMBT3904)
- **5 V DC barrel-jack input** (DC-005, 5.5 × 2.1 mm, centre positive) with a **PTC resettable fuse** (2.5 A hold / 5 A trip) and an **SMBJ5.0A TVS diode**
- **Factory assembly ready**: Gerbers, JLCPCB BOM and placement files included
- **MIT licensed**: KiCad project, firmware and docs

## Specs

| | |
|---|---|
| Cells | 6 × single-cell Li-ion, 4.2 V (18650) |
| Charger chips | 6 × TP4056, PROG 3.9 kΩ → about 300 mA each |
| Stop voltage | 3.5 V – 4.2 V per cell, 0.1 V steps |
| Input | DC-005 barrel jack, **5 V only**, centre-positive, "5V 2A" printed on the board |
| Input protection | PTC fuse F1 (2.5 A hold / 5 A trip), SMBJ5.0A TVS diode D1. **No active over-voltage cut-off.** |
| MCU | ESP32-C3 Super Mini |
| Voltage sensing | 100 kΩ / 100 kΩ dividers → 74HC4051 mux → ESP32 ADC, calibratable |
| I/O expander | PCF8574T at 0x20 (CE pins, buttons) |
| Display | 0.96" SSD1306 OLED, 128×64, I2C 0x3C |
| Board | 74 × 98 mm, 2 layers, 1.6 mm, four M3 holes |
| Assembly | 82 SMD parts placed by JLCPCB; ESP32, OLED, DC jack, PTC fuse, terminals, buttons and 4 capacitors by hand |

## Documentation

| Guide | What you will find |
|---|---|
| [Getting started](docs/getting-started.md) | What it is, what you need, the build in five steps |
| [Ordering the PCB](docs/ordering-pcb.md) | Step-by-step JLCPCB order with assembly |
| [Assembly guide](docs/assembly-guide.md) | Hand-soldering, part orientation, first power-up checks |
| [Bill of materials](docs/bill-of-materials.md) | Every part, what it does and where to buy it (including the right DC jack) |
| [Firmware](docs/firmware.md) | Arduino IDE / arduino-cli setup, flashing, Wi-Fi settings |
| [Using the charger](docs/using-the-charger.md) | Buttons, OLED symbols, web dashboard, serial commands, calibration |
| [Troubleshooting](docs/troubleshooting.md) | Common problems and fixes |
| [FAQ](docs/faq.md) | Quick answers |
| [Safety](docs/safety.md) | Lithium safety and electrical limits. **Read this first.** |
| [Design notes](docs/design-notes.md) | Block diagram, pin map, power path, known limitations |

## Quick start

1. **Read** [safety](docs/safety.md).
2. **Order** the board: upload [`manufacturing/ESP32_6ch_charger_gerbers.zip`](manufacturing/ESP32_6ch_charger_gerbers.zip) to JLCPCB, and for assembly add [`ESP32_6ch_charger_JLC_BOM.csv`](manufacturing/ESP32_6ch_charger_JLC_BOM.csv) and [`ESP32_6ch_charger_JLC_CPL.csv`](manufacturing/ESP32_6ch_charger_JLC_CPL.csv). → [details](docs/ordering-pcb.md)
3. **Buy a suitable DC jack** (generic DC-005, 5.5 × 2.1 mm, 3-pin, rated for 2 A or more). Not every barrel jack fits. → [details](docs/bill-of-materials.md#the-dc-jack-j1)
4. **Solder** the DC jack, PTC fuse, ESP32-C3 Super Mini, OLED header, six screw terminals, two buttons and four capacitors. → [details](docs/assembly-guide.md)
5. **Check** the power with a multimeter before inserting any cell.
6. **Flash** the firmware in [`firmware/Jojo_Charger/`](firmware/Jojo_Charger/) with the Arduino IDE (board **ESP32C3 Dev Module**, **USB CDC On Boot: Enabled**). → [details](docs/firmware.md)
7. **Charge**: power it from a **5 V** DC supply (centre positive), connect a cell (+ on the top screw), and open Wi-Fi **Jojo-Charger** → `http://192.168.4.1/` (default password `jojocharge`, change it in `config.h`). → [details](docs/using-the-charger.md)

## Important notes

- Use a **5 V, centre-positive** DC supply of **2 A or more** and nothing else. **Never plug in a 9 V, 12 V or other adapter.** This board has no active over-voltage cut-off.
- **Unplug the DC supply before plugging into the ESP32's own USB port.** (Printed on the board: UNPLUG DC BEFORE USB.)
- Lithium cells can be dangerous. Never leave charging cells unattended, and never leave a reversed cell in a slot.

## Repository layout

| Folder | Contents |
|---|---|
| [`docs/`](docs/) | Guides (see the table above) and images |
| [`hardware/ESP32_6ch_charger/`](hardware/ESP32_6ch_charger/) | KiCad PCB project and 3D models |
| [`hardware/Charger.pretty/`](hardware/Charger.pretty/) | Custom footprints (including the DC-005 jack and the PTC fuse) |
| [`hardware/scripts/`](hardware/scripts/) | Python scripts used to generate and fix up the board (build history; paths are specific to the author's machine) |
| [`manufacturing/`](manufacturing/) | Gerbers (folder and zip), JLCPCB BOM and CPL, Mouser BOMs |
| [`firmware/Jojo_Charger/`](firmware/Jojo_Charger/) | Arduino firmware for the ESP32-C3 |
| [`3d-model/`](3d-model/) | Zipped STEP model of the assembled board |

## Pictures

| Top | Bottom |
|---|---|
| ![Top](docs/images/ESP32_6ch_charger_top.png) | ![Bottom](docs/images/ESP32_6ch_charger_bottom.png) |

Labelled top-side layout: [docs/images/pcb_top_layout.png](docs/images/pcb_top_layout.png). Web dashboard preview: [firmware/Jojo_Charger/web_preview.png](firmware/Jojo_Charger/web_preview.png)

## Contributing

Improvements are very welcome: board fixes, firmware features, enclosures, test results, photos and docs. Read [CONTRIBUTING.md](CONTRIBUTING.md), then open an issue, start a discussion or send a pull request.

## License

MIT, see [LICENSE](LICENSE). Made by C&C TECH, Warren, Michigan.
