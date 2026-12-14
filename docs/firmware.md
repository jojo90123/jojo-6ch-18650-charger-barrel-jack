# Firmware

The firmware is an Arduino sketch for the ESP32-C3 Super Mini. It lives in [firmware/Jojo_Charger/](../firmware/Jojo_Charger/):

| File | What it holds |
|---|---|
| `Jojo_Charger.ino` | The main program |
| `config.h` | Pin numbers, limits, timing and the **Wi-Fi settings** |
| `webpage.h` | The web page the ESP32 serves |

You can use the Arduino IDE (easiest to start with) or the command-line tool arduino-cli.

## Option A: Arduino IDE

### 1. Install the IDE and the ESP32 board support

1. Install the Arduino IDE (version 2 is easiest) from arduino.cc.
2. Open **File → Preferences** and paste this into **Additional boards manager URLs**:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. Open **Tools → Board → Boards Manager**, search for **esp32** (by Espressif Systems) and install it.

### 2. Install the libraries

Open **Sketch → Include Library → Manage Libraries** and install:

- **Adafruit SSD1306**
- **Adafruit GFX Library**
- **Adafruit BusIO** (it may install automatically with the other two)

The Wi-Fi, web server, Wire (I2C) and Preferences libraries come with the ESP32 board package, and the PCF8574 chip is controlled directly, so no other library is needed.

### 3. Open the sketch

Open `firmware/Jojo_Charger/Jojo_Charger.ino`. The other two files open as tabs automatically. Keep all three in the same folder.

### 4. Choose the board settings

From the **Tools** menu:

| Setting | Value |
|---|---|
| Board | **ESP32C3 Dev Module** |
| USB CDC On Boot | **Enabled** |
| CPU Frequency | 160 MHz |
| Flash Size | 4 MB |
| Partition Scheme | Default 4MB with spiffs |
| Upload Speed | 921600 (use 115200 if uploads fail) |
| Port | the port that appears when you plug the Super Mini in |

**USB CDC On Boot = Enabled** is important. Without it, the Serial Monitor stays empty.

### 5. Upload

Click **Upload**. When it says "Done uploading", open **Tools → Serial Monitor** at **115200 baud**. You should see:

```
Jojo 6-ch 18650 charger
AP SSID Jojo-Charger  http://192.168.4.1
Type 'status' or 'cal 1 4.12'
```

(If the OLED is not connected yet, you will also see "SSD1306 not found at 0x3C". That is fine for a test on the bench.)

## Option B: arduino-cli

```bash
arduino-cli core update-index
arduino-cli core install esp32:esp32
arduino-cli lib install "Adafruit SSD1306" "Adafruit GFX Library" "Adafruit BusIO"

# from the firmware/ folder:
cd firmware
arduino-cli compile --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc Jojo_Charger
arduino-cli upload  --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc -p /dev/ttyACM0 Jojo_Charger
```

Replace `/dev/ttyACM0` with your port (on Windows it looks like `COM5`; `arduino-cli board list` shows it). To watch the output: `arduino-cli monitor -p /dev/ttyACM0 -c baudrate=115200`.

## Flashing the Super Mini

- Plug the Super Mini into your computer with a USB-C **data** cable (not a charge-only cable).
- If the upload cannot connect, put the board into download mode: **hold BOOT, tap RESET, release BOOT**. Or unplug it, hold BOOT, and plug it in.
- Once soldered onto the charger board, you can still flash it through its own USB-C port at the bottom edge. Rules when it is on the board:
  - **Unplug the DC supply (barrel jack, top edge) before plugging into the ESP32's USB-C.** This is also printed on the board: UNPLUG DC BEFORE USB.
  - The ESP32's USB powers only the ESP32, OLED and logic parts. The chargers are **not** powered, so cells will not charge until you plug in the DC supply.
  - Never connect a non-5 V source to the ESP32's own USB-C port. It is not behind the board's fuse or TVS diode.

## Wi-Fi settings (config.h)

Open `config.h` and find the Wi-Fi block at the end:

```cpp
#define WIFI_AP_SSID  "Jojo-Charger"
#define WIFI_AP_PASS  "jojocharge"

#define WIFI_STA_SSID  ""
#define WIFI_STA_PASS  ""
```

| Setting | Meaning |
|---|---|
| `WIFI_AP_SSID` | Name of the Wi-Fi network the charger creates. |
| `WIFI_AP_PASS` | Its password. **Change this** from the default. It must be **8 or more characters**. If it is shorter than 8 characters, the firmware falls back to an **open network with no password**. Leave it empty on purpose for an open network. |
| `WIFI_STA_SSID` / `WIFI_STA_PASS` | Optional: your home Wi-Fi. If you fill these in, the charger also joins your home network (it waits up to 8 seconds) and prints its home-network address in the Serial Monitor as `STA http://…`. The Jojo-Charger network keeps running as well. |

After changing anything in `config.h`, upload the sketch again.

The default address of the dashboard is always **http://192.168.4.1/** when you are connected to the Jojo-Charger network.

## Other settings in config.h

You normally don't need to change these.

| Setting | Default | Meaning |
|---|---|---|
| `STOP_MIN` / `STOP_MAX` / `STOP_STEP` | 3.5 V / 4.2 V / 0.1 V | Range of the per-cell stop voltage |
| `STOP_DEFAULT` | 4.2 V | Stop voltage on first start |
| `STOP_HYST` | 0.08 V | After "done", charging resumes this far below the stop voltage |
| `EMPTY_V` | 0.45 V | Below this a slot counts as empty (or isolated or reversed) |
| `MEASURE_PERIOD_MS` | 800 | Time between voltage measurements |
| `MUX_SETTLE_MS` | 10 | Wait after switching the analog mux channel |
| `CAL_DEFAULT` | 1.00 for each cell | Built-in calibration factors (the saved calibration overrides this) |

The pin numbers are fixed by the board layout. Don't change them unless you change the hardware. See the pin map in [design-notes.md](design-notes.md#pin-map).

## Settings are stored in the ESP32

Each cell's stop voltage and calibration factor are saved in the ESP32's flash memory and survive power-offs and re-flashing the sketch (unless you erase the whole flash).

Next: [using-the-charger.md](using-the-charger.md).
