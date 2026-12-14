# Frequently asked questions

## General

**What cells does it charge?**
Standard single-cell lithium-ion 18650 cells with a full-charge voltage of **4.2 V**. It is **not** for LiFePO4 (3.2 V / 3.65 V) cells, NiMH cells, or anything else.

**Can it charge other sizes, like 21700 or 14500?**
The electronics only care about voltage (4.2 V Li-ion) and current (about 300 mA), so other single Li-ion cells could be wired to the screw terminals. Only 18650 is what the project is designed and documented for, and you are responsible for checking the cell's maximum charge current. 300 mA is a gentle rate for most cells.

**Does it have 18650 holders on the board?**
No. Each channel has a screw terminal. Connect each cell with wires, or use an 18650 holder that has leads.

**How fast does it charge?**
Each channel charges at about **300 mA** (the 3.9 kΩ resistor sets this; the TP4056 formula is roughly 1200 ÷ R). The firmware also briefly pauses charging about every 0.8 seconds to measure voltages, so the real average is a little lower. As a rough rule, a 2500 mAh cell empty-to-full takes on the order of 8 to 10 hours. This is an estimate, not a measured figure.

**Does it charge all six cells at the same time?**
Yes. Each channel has its own charger chip and they do not share current limits, so six cells at once draw roughly 1.9 A from the 5 V supply.

**Can I use a phone charger?**
Only if it is a **5 V** supply with a **5.5 × 2.1 mm, centre-positive barrel plug**, rated **2 A or more**. A phone charger with a USB socket will not plug into this board's barrel jack. For USB-C power, see the [USB-C version](https://github.com/jojo90123/jojo-6ch-18650-charger).

**Can I use a USB-PD / fast charger?**
Not directly: this version has a barrel jack, not a USB-C power input. Don't use a barrel adapter that outputs more than 5 V.

**What happens if I plug in a 12 V adapter?**
**Don't.** This version has no over-voltage cut-off. A 12 V adapter can overheat the TVS diode D1 and damage the board and the ESP32. If you want a board that shuts off on too-high voltage, use the [USB-C version](https://github.com/jojo90123/jojo-6ch-18650-charger). See [safety.md](safety.md).

## Features

**Can I stop charging early, for example at 4.0 V?**
Yes. Pick any stop voltage from 3.5 V to 4.2 V, per channel, with the buttons or the web page. See [using-the-charger.md](using-the-charger.md#stop-voltages).

**Does it work without Wi-Fi?**
Yes. The OLED and the two buttons work on their own. Wi-Fi is just for the dashboard.

**Does it need the internet?**
No. It creates its own Wi-Fi network. The web page is stored on the ESP32.

**Can I connect it to my home Wi-Fi?**
Yes, put your network name and password in `WIFI_STA_SSID` and `WIFI_STA_PASS` in config.h and re-flash. See [firmware.md](firmware.md#wi-fi-settings-configh).

**Is the dashboard password-protected?**
The Wi-Fi network is protected by the password in config.h (default `jojocharge`, so change it). There is no separate login on the page itself, and anyone who joins the Wi-Fi network can change settings.

**Does it discharge or test cell capacity?**
No. It only charges. The percentage on the web page is a rough estimate from voltage.

**Does it show a "charge done" light?**
There are no LEDs on the board. Done is shown as `*` on the OLED and DONE on the web page.

## Building

**Do I need to know how to solder SMD parts?**
Not if you order assembly: JLCPCB solders all 82 small parts. You solder only through-hole parts (including the DC jack and PTC fuse) and the ESP32 module. See [ordering-pcb.md](ordering-pcb.md).

**Can I use a different ESP32 board?**
The board is designed for the **ESP32-C3 Super Mini** pad layout. Other modules would need a different footprint. Some Super Mini clones vary slightly, so check that your pad labels match.

**Can I use a different OLED?**
A 0.96" SSD1306 128×64 I2C display at address 0x3C. Check the pin order matches GND – VDD – SCL – SDA.

**Which file do I send to JLCPCB?**
The Gerber zip, the JLC BOM and the JLC CPL, all in [manufacturing/](../manufacturing/). See [ordering-pcb.md](ordering-pcb.md).

**Can I edit the board?**
Yes: open the KiCad project in [hardware/ESP32_6ch_charger/](../hardware/ESP32_6ch_charger/) with KiCad 9 (the file was saved by KiCad 9.0). Custom footprints are in [hardware/Charger.pretty/](../hardware/Charger.pretty/). If you improve it, please send a pull request. See [CONTRIBUTING.md](../CONTRIBUTING.md).

**What's in hardware/scripts?**
Python scripts used to generate and fix up the board layout. You don't need them to order or build a board.

## Safety

**Is it safe to leave unattended?**
No. Don't leave charging lithium cells unattended, particularly on a new build. See [safety.md](safety.md).

**What if I put a cell in backwards?**
Each channel has reverse-cell protection that is designed to keep a reversed cell isolated, and the display shows `--`. Remove it right away. Don't depend on this as a safety feature.

## Licence and help

**Can I sell boards made from this design?**
The project is under the MIT license: you may use, change and sell it as long as the copyright and license notice stay with it. See [LICENSE](../LICENSE).

**Where do I ask questions?**
Open an [issue](https://github.com/jojo90123/jojo-6ch-18650-charger-barrel-jack/issues) or a thread in Discussions.
