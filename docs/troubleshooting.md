# Troubleshooting

Find your symptom, then try the fixes in order. If nothing helps, open an [issue](https://github.com/jojo90123/jojo-6ch-18650-charger-barrel-jack/issues/new/choose) and include what you see and the Serial Monitor output from the `status` command.

## The board has no power

Nothing lights up on the OLED, no Wi-Fi network.

1. **Check the supply.** Use a **5 V DC, centre-positive** supply on the barrel jack at the **top** edge, not the ESP32's USB port at the bottom. Measure the supply's output with a multimeter and check the plug polarity and size (5.5 × 2.1 mm).
2. **Measure the 5 V rail** at the legs of C1. About 5 V expected. If it reads 0 V, check the DC jack solder joints (all three lugs) and the PTC fuse F1 and its solder joints.
3. **Is the supply wrong?** This board has **no over-voltage cut-off**. If you accidentally used a higher-voltage adapter, unplug it at once, and check D1 (TVS diode) and the other parts for heat or damage before trying again.
4. **Is the voltage too low?** A weak, long or thin supply cable can sag when six cells draw about 1.9 A. Also check that the jack itself is rated for 2 A or more; a 0.5 A-rated jack can get hot or drop voltage.
5. **Short on the rail?** If the supply keeps shutting off, or F1 becomes hot, the PTC fuse (2.5 A hold / 5 A trip) may be tripping. Unplug, let it cool, and check for a solder bridge, and make sure no cell is wired backwards.
6. **Is the ESP32 installed?** The 5 V rail can be present without the ESP32, but the 3.3 V rail is made by the ESP32 module, so nothing else will work without it.

## The OLED stays blank

1. Check the **pin order**: GND – VDD – SCK – SDA on the board must match the module. See [assembly-guide.md](assembly-guide.md#part-orientation-cheat-sheet).
2. Check the 3.3 V rail at C3/C4.
3. Open the Serial Monitor. If it says **SSD1306 not found at 0x3C**, the screen isn't answering. Check the solder on the four pins. The firmware expects a 128×64 SSD1306 at address 0x3C.
4. The first 2.5 seconds show a splash screen. Wait for it.

## The Serial Monitor shows nothing

- Set **USB CDC On Boot = Enabled** and upload again ([firmware.md](firmware.md#4-choose-the-board-settings)).
- Set the monitor to **115200 baud**.
- Use a data cable, not a charge-only cable.
- Press the Super Mini's RESET button after opening the monitor.

## Upload fails or the board isn't found

- Hold **BOOT**, tap **RESET**, release **BOOT**, then upload again.
- Try a different USB cable and port. Lower the upload speed to 115200.
- If the Super Mini is on the charger board, **unplug the DC supply** first.

## I can't see the Jojo-Charger Wi-Fi

- Wait about 10 seconds after power-up.
- The serial output shows the AP name. If you changed `WIFI_AP_SSID` in config.h, look for that name.
- If your password in config.h is **shorter than 8 characters**, the firmware starts an **open** network with no password instead.
- Try moving closer. The ESP32-C3's antenna is small.

## The web page won't open

- Make sure you are joined to **Jojo-Charger**, then go to **http://192.168.4.1/** (type the full address; some phones search instead).
- Some phones turn off Wi-Fi networks without internet and fall back to mobile data. Confirm the connection stays on, or temporarily turn off mobile data.
- If the page says **offline** or **Waiting for the charger…**, the ESP32 may have reset. Check the power.

## A cell shows "--" or EMPTY

- The cell isn't making contact. Check the screw terminals and the wires.
- The cell is **reversed**. A reversed cell is isolated, so it looks like an empty slot. Remove it and check polarity.
- The cell's voltage is below **0.45 V**, which the firmware treats as empty. A cell this low may be damaged. Don't keep trying to charge it. See [safety.md](safety.md).
- The cell's own protection circuit has tripped (if it has one). Some protected cells show 0 V until they are woken up by a charger.

## A cell doesn't charge (no + shown)

- Wait several seconds; the firmware confirms a cell with two readings.
- If the box shows `*` (done) the cell already reached its stop voltage. Raise the stop voltage with SET, or check that it isn't set low by accident.
- Check the 5 V rail with a meter while a cell is connected.
- If **no** channel charges at all, confirm the ESP32 is installed and running. The CE pull-ups for the charger chips use the 3.3 V rail made by the ESP32.

## The voltage shown differs from my multimeter

- Calibrate that channel: [using-the-charger.md](using-the-charger.md#calibration).
- Compare at the screw terminals, not at the cell holder far away.
- A cell that is charging reads a little higher on a meter than the firmware's reading, which is taken with charging briefly paused.

## The cell never reaches the stop voltage / shows "+" forever

- The displayed value is a measurement through resistor dividers. Calibrate for the best accuracy.
- The TP4056 charger itself ends charging at about 4.2 V. The charger status pins aren't connected to the ESP32, so the display decides from the voltage alone.
- If the stop voltage is 4.2 V and the cell sits just below that, the display may keep showing **+** for a while. Setting the stop voltage to 4.1 V gives a clearer "done".

## The cells get hot

Unplug the supply. **Stop and read [safety.md](safety.md).** Warm is normal for TP4056 chips (they are linear chargers); a hot *cell* is not.

## The ESP32's little blue LED flickers

Normal. GPIO8 is both the I2C data line and the module's onboard LED, so it blinks with I2C traffic.

## The buttons don't respond

- Check the solder joints of SW1/SW2.
- Check the I/O expander U8 solder joints (SOIC-16). The firmware expects a **PCF8574T at address 0x20**, not the PCF8574A.
- Check the I2C pull-ups RPU1/RPU2 (4.7 kΩ).

## I reflashed and lost settings

Stop voltages and calibration live in the ESP32's flash. If you chose "erase all flash" before uploading, they reset to defaults (4.2 V and calibration 1.00). Set them again.
