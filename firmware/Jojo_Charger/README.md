# Jojo 6-channel 18650 charger — ESP32-C3 firmware

For the ESP32-C3 Super Mini soldered to the Jojo charger PCB (`ESP32_6ch_charger`).
The pin map matches the finished KiCad netlist.

## What it does

- Charging starts by itself when you insert a cell (each TP4056 CE is held high
  through a 10 kΩ pull-up; the PCF8574 only pulls CE low to *stop*).
- Each cell has its own stop voltage, 3.5–4.2 V in 0.1 V steps, saved in flash.
  SELECT picks a cell; SET steps that cell’s stop voltage (hold SET to repeat).
  The same settings are on the web page and stay in sync.
- The 0.96" OLED shows all 6 voltages at once (2×3 grid). No percentages on
  the screen. `--` means empty, isolated, or reversed. `+` = charging, `*` = done.
  The footer shows the selected cell’s stop voltage.
- The web page (on the ESP32, no internet needed) shows voltage *and* percentage,
  a filling battery icon, status, and per-cell stop controls.

## Board settings (Arduino IDE / arduino-cli)

| Setting | Value |
|---|---|
| Board | **ESP32C3 Dev Module** (`esp32:esp32:esp32c3`) |
| USB CDC On Boot | **Enabled** |
| CPU Frequency | 160 MHz |
| Flash Size | 4 MB |
| Partition Scheme | Default 4MB with spiffs |
| Upload Speed | 921600 (or 115200 if upload fails) |
| Port | the ESP32-C3 USB-C port |

arduino-cli (from this folder’s parent):

```bash
arduino-cli compile --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc Jojo_Charger
arduino-cli upload  --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc -p /dev/ttyACM0 Jojo_Charger
```

To enter download mode on a Super Mini: hold BOOT, tap RESET, release BOOT
(or unplug, hold BOOT, plug in). Enable “USB CDC On Boot” so the serial
monitor works after reset.

## Libraries to install

- **Adafruit SSD1306**
- **Adafruit GFX Library** (and its dependency **Adafruit BusIO**)

`WiFi`, `WebServer`, `Wire`, and `Preferences` ship with the ESP32 core.
The PCF8574 is driven with `Wire` directly — no extra I2C library.

Arduino IDE: Sketch → Include Library → Manage Libraries, search for the
three Adafruit names above.

arduino-cli:

```bash
arduino-cli lib install "Adafruit SSD1306" "Adafruit GFX Library" "Adafruit BusIO"
```

## How to open the web page

1. Power the board from the 5 V barrel jack. (USB-C alone powers only the
   ESP32, OLED and I2C parts, not the chargers. See the USB note below.)
2. On your phone or laptop, join the Wi-Fi network **Jojo-Charger**.
   The default password is **jojocharge** (change it in `config.h`,
   `WIFI_AP_PASS`; use 8+ characters, or leave it empty for an open AP).
3. Open a browser to **http://192.168.4.1/**
4. The six battery cards update about once a second. Tap **+** / **−** or
   drag a slider to set that cell’s stop voltage. Tap a card to select it
   (same as the SELECT button).

To also join your home Wi-Fi, put the network name and password in
`WIFI_STA_SSID` / `WIFI_STA_PASS` in `config.h` and re-flash. The AP still
runs. The Serial monitor prints the LAN address as `STA http://…`.

## Calibration

The sense path is a 100 kΩ / 100 kΩ divider into the 4051 mux (TC74HC4051AF,
CD4051B-compatible pinout), then GPIO0. COM has a 1 nF C0G filter cap
(τ ≈ 50 µs with the 50 kΩ divider), and the firmware waits `MUX_SETTLE_MS`
(10 ms) after each mux change, so one channel cannot bleed into the next.
The firmware uses `analogReadMilliVolts` × 2 × a per-cell factor
(default 1.00). After a one-time cal you should be within about ±0.05 V.

1. Insert a cell in the channel you want to cal (a partly charged cell is fine).
2. Measure that cell at the screw terminal with a DMM (right at + and −).
3. Either:
   - **Web:** open the card’s **Calibrate…**, type the DMM reading, tap **Set**.
   - **Serial** (115200 baud, USB CDC): `cal 1 4.12`  (channel 1, DMM = 4.12 V).
4. The new factor is saved in NVS and survives resets.

`status` (or `s`) on Serial dumps all six voltages, stops, and cal factors.
`stop 3 3.8` sets channel 3’s stop voltage to 3.8 V.

## Pin map (from the KiCad netlist)

| Function | Connection |
|---|---|
| I2C SDA / SCL | ESP32 GPIO8 / GPIO9 (4.7 kΩ to 3V3) |
| ADC | ESP32 GPIO0 ← 4051 COM (1 nF C0G to GND) |
| Mux A / B / C | GPIO1 / GPIO3 / GPIO4 → 4051 pins 11 / 10 / 9 |
| Sense order | 4051 Y0–Y5 = cell 1–6 (select value = channel − 1) |
| PCF8574T address | **0x20** (A0=A1=A2 strapped to GND) |
| CE1–CE6 | PCF8574 P0–P5 → TP4056 CE, **active HIGH** (write 0 to stop) |
| SELECT / SET | PCF8574 P6 / P7, active low to GND |
| OLED | 0x3C, header GND / VDD / SCK / SDA |

## Notes

- A reversed cell is isolated by the AO3401 / MMBT3904 protection and looks
  like an empty slot on the ADC (the OLED shows `--`). The web page will
  also show EMPTY. Do not leave a reversed cell in a terminal.
- GPIO8 is also the Super Mini’s onboard LED, so the LED may flicker with
  I2C traffic. That is normal.
- Charge current is set by the 3.9 kΩ PROG resistors (~300 mA/cell), not
  by this firmware.
- Percentages on the web page are a voltage-to-capacity estimate and run a
  bit high while a cell is still charging.
- **Unplug the 5 V DC jack before plugging in USB** (also printed on the
  board next to the ESP32). The ESP32's 5V pin is fed through an OR-ing
  Schottky (D2, B5819W), so USB can't backfeed the charger rail, but some
  Super Mini clones have no diode of their own between USB VBUS and their
  5V pin. Use 5 V adapters only (the silkscreen says 5V 2A ONLY).
- Barrel jack: generic DC-005 (5.5 × 2.1 mm, three blade lugs). Both the
  front lug and the side lug are tied to GND, so either lug can be the sleeve.
- Mounting: 4 × M3 holes (3.2 mm, GND). H3 (lower left, under the CH3
  terminal) sits next to the OLED, so use an **M3 standoff or screw head no
  more than 5.5 mm across** there, or put the OLED on a taller header.
