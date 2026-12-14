# Design notes

How the board works, for the curious. Everything here comes from the KiCad project in [hardware/ESP32_6ch_charger/](../hardware/ESP32_6ch_charger/), the files in [manufacturing/](../manufacturing/) and the firmware.

## Block diagram

```mermaid
flowchart LR
    JACK["DC barrel jack J1<br/>(5 V only)"] --> PTC["PTC fuse F1<br/>2.5 A hold / 5 A trip"]
    PTC --> RAIL["5 V rail<br/>(TVS D1 to GND)"]
    RAIL --> TP["6 x TP4056<br/>~300 mA each"]
    RAIL --> DIODE["D2 Schottky"] --> ESP["ESP32-C3 Super Mini"]
    ESP -->|"3V3 rail"| LOGIC["Logic 3.3 V:<br/>74HC4051 mux, PCF8574,<br/>OLED, pull-ups"]
    TP --> RP["Per-channel reverse<br/>protection (AO3401A + MMBT3904)"]
    RP --> CELL["Screw terminal + 18650 cell x 6"]
    CELL -->|"100k / 100k divider<br/>+ BAT54S clamp"| MUX["74HC4051 mux"]
    MUX -->|"COM to GPIO0"| ESP
    ESP <-->|"I2C: GPIO8 / GPIO9"| PCF["PCF8574 I/O expander"]
    PCF -->|"CE1..CE6"| TP
    BTN["SELECT / SET buttons"] --> PCF
    ESP <-->|"I2C 0x3C"| OLED["0.96 in OLED"]
    ESP -.->|"Wi-Fi AP: Jojo-Charger"| PHONE["Phone / laptop<br/>web dashboard"]
```

## How it works in plain words

1. **Power in.** 5 V enters through the DC barrel jack and goes through the PTC fuse onto the 5 V rail. If the current gets too big the fuse heats up and cuts it off until it cools. A TVS diode clips short spikes.
2. **Six chargers.** The 5 V rail feeds six TP4056 chips. Each charges its own cell, and each is fixed at about 300 mA by a 3.9 kΩ resistor.
3. **Reverse protection.** Between each TP4056 and its cell sits a P-channel MOSFET (AO3401A) that is kept off until the cell's + terminal is positive. A small NPN transistor (MMBT3904) switches it on. A reversed cell therefore never connects to the charger.
4. **Measuring.** Each cell's voltage goes through a 100 kΩ / 100 kΩ divider (half the voltage), through a BAT54S clamp diode, into a 4051 analog multiplexer. The mux connects one channel at a time to the ESP32's analog pin (GPIO0). A 1 nF C0G capacitor filters that line.
5. **Control.** An I2C I/O expander (PCF8574T) drives each TP4056's CE (chip enable) pin. Each CE pin is held high by a 10 kΩ pull-up, so charging begins by itself; the ESP32 only pulls CE **low to stop** a channel at its stop voltage. The same expander reads the two buttons.
6. **Interface.** The OLED shows the voltages. A web page stored in the ESP32 shows the same data over its own Wi-Fi network.

### The measuring cycle

About every 0.8 seconds the firmware briefly switches **all** chargers off (about 40 ms), reads each of the six cells (10 ms settle plus an average of 10 samples each), decides whether each cell is charging or done, and then switches the chargers back on as needed. Measuring with charging off means it reads the cell, not the charger's output voltage.

## Pin map

| Function | Connection |
|---|---|
| I2C SDA / SCL | ESP32 GPIO8 / GPIO9 (4.7 kΩ pull-ups to 3.3 V) |
| Analog input | ESP32 GPIO0 ← 4051 COM (1 nF C0G to GND) |
| Mux select A / B / C | GPIO1 / GPIO3 / GPIO4 → 4051 pins 11 / 10 / 9 |
| Mux inputs | Y0–Y5 = cell 1–6 (select value = channel – 1). Y6 and Y7 are tied to GND. |
| PCF8574T address | **0x20** (A0 = A1 = A2 = GND) |
| CE1–CE6 | PCF8574 P0–P5 → TP4056 CE (**active high**: write 0 to stop) |
| SELECT / SET | PCF8574 P6 / P7 (buttons to GND, active low) |
| OLED | I2C address 0x3C, header order GND / VDD / SCK / SDA |

## Power path and input protection

```
5 V DC jack (J1) → PTC fuse F1 → 5 V rail (TVS D1, C1, C12/C36/C45, C2) → TP4056s, D2 → ESP32 5V pin
```

The input is deliberately simple:

| Part | Role |
|---|---|
| **J1** DC-005 barrel jack | Pin 1 (the plug's centre pin / tip) is the 5 V input. The two other lugs are both tied to GND. |
| **F1** PTC fuse (JK30-250 class) | 2.5 A hold / 5 A trip, 30 V. Limits fault current and resets itself after cooling. |
| **D1** SMBJ5.0A TVS diode | Between the 5 V rail and GND. Clips short spikes. |
| **C1** 220 µF + C12/C36/C45 10 µF + C2 100 nF | Bulk and decoupling capacitors on the rail. |

The board is printed **INPUT 5V 2A ONLY** with a centre-positive (**+ CENTER**) symbol next to the jack.

**This is not an over-voltage cut-off.** The TVS diode clips surges, but a sustained wrong voltage is not switched off. The design review of this revision notes that a 12 V adapter rated below 5 A could overheat D1 before the 5 A trip point of F1 is reached, and could threaten the ESP32 module's 3.3 V regulator. Use a 5 V supply only. (The [USB-C version](https://github.com/jojo90123/jojo-6ch-18650-charger) of this board replaces this input with an eFuse that does cut off above about 5.9 V.) There is also no dedicated reverse-polarity protection circuit, so only use a centre-positive supply.

The ESP32 module's own 5 V pin is fed through the Schottky diode **D2** (B5819W) from the 5 V rail, so the module's USB cannot push power back into the charger rail. Some Super Mini clones have no diode of their own between USB VBUS and their 5V pin, so **unplug the DC supply before plugging into the ESP32's USB port** (printed on the board as UNPLUG DC BEFORE USB).

### 3.3 V

There is no separate regulator. The board's 3.3 V rail comes from the **ESP32 Super Mini's own regulator**. The mux, the I/O expander, the I2C pull-ups, the CE pull-ups, the clamp diodes and the OLED all use that rail. Without the ESP32 installed, there's no 3.3 V and the TP4056 CE pins are not pulled high, so nothing charges.

## Board facts

| | |
|---|---|
| Outline | 74 × 98 mm (from the Edge.Cuts layer) |
| Layers / thickness | 2 / 1.6 mm |
| Mounting | 4 × M3 holes (3.2 mm), grounded pads |
| KiCad version of the project file | 9.0 |
| Parts placed by JLCPCB | 82 (15 BOM lines) |
| Hand-soldered | DC jack, PTC fuse, ESP32-C3 Super Mini, OLED header and module, 6 screw terminals, 2 buttons, C1 and three through-hole ceramics |
| Last DRC check (re-run on the files in this repository) | 0 errors, 0 unconnected pads, 14 warnings (silkscreen text height only) |

## Known limitations

These are limitations of the design as released. Some are by design, some are things to be aware of.

1. **Untested first release.** The documentation is derived from the design files. No build photos or bench measurements are published yet.
2. **No charge-status feedback.** The TP4056 CHRG and STDBY pins are left unconnected. The firmware infers "charging" and "done" from voltage only. With a stop voltage of 4.2 V, the TP4056 may end the charge by itself while the display still shows `+` for a while.
3. **No protection on the cell side.** There is no DW01-style protection IC on the board. Cell safety depends on good cells and attentive use.
4. **Temperature sensing is not used.** The TP4056 TEMP pins are tied to ground.
5. **A reversed cell looks like an empty slot** (`--` / EMPTY), because the protection circuit isolates it and the reading goes to about 0 V. The firmware has a "reversed" state, but the current hardware never reaches it.
6. **Standby drain with cells left in.** When the 5 V supply is unplugged and charged cells stay connected, each BAT54S clamp can leak roughly 17 µA per channel into the unpowered 3.3 V rail (about 100 µA in total, an estimate from the design review). Remove cells when the board is not powered.
7. **Brief charge pauses.** The measuring cycle pauses all chargers briefly about every 0.8 s, so the average current is a little under 300 mA.
8. **Percentages are estimates**, based on a voltage lookup table in the firmware. They run high during charging.
9. **5 V only, and no over-voltage cut-off.** The input accepts a 5 V centre-positive supply only. A higher-voltage adapter is **not** rejected by the board and can cause damage. There is no reverse-polarity protection circuit either.
10. **Super Mini clone differences.** Some clones have no diode between their USB VBUS and 5V pin. Never put a non-5 V source into the module's USB port.
11. **Mechanical clearance at H3.** The lower-left mounting hole is close to the OLED, so use an M3 screw head or standoff no wider than 5.5 mm there.
12. **The module LED flickers** because GPIO8 is shared between I2C data and the Super Mini's onboard LED.
13. **Linear chargers make heat.** TP4056 chips dissipate heat while charging. Each has thermal vias under its exposed pad. Keep the board in free air.
14. **DC jack rating.** Some generic DC-005 jacks are only rated 0.5 A. The board can draw about 2 A, so choose a jack rated 2–3 A (see [bill-of-materials.md](bill-of-materials.md#the-dc-jack-j1)).
15. **Silkscreen text.** Fourteen small reference labels are below the KiCad minimum text height (cosmetic).
16. **Dashboard security.** The web page has no login. The only protection is the Wi-Fi password.

## Ideas for improvement

If you want to help, these are good starting points: connect the TP4056 CHRG/STDBY pins to spare I/O, add a cell temperature input, add on-board 18650 holders, write an enclosure, add a captive portal or mDNS name, or publish real test and charging-curve data. See [CONTRIBUTING.md](../CONTRIBUTING.md).
