# Using the charger

> [!CAUTION]
> **5 V ONLY. Do not plug in a 9 V, 12 V, 19 V laptop or any higher-voltage adapter.**
> **This board has no over-voltage cut-off and no reverse-polarity protection.** A higher voltage will damage the ESP32 and the charger chips, and may damage the batteries. **Lithium cells can catch fire.**
> **Use a 5 V, 2–3 A, 5.5 × 2.1 mm centre-positive adapter, and check the label before plugging in.** Many barrel-jack adapters look identical but are 9 V or 12 V. If you are not sure, measure the adapter with a multimeter first.

Once the board is built and flashed ([assembly-guide.md](assembly-guide.md), [firmware.md](firmware.md)), this page covers day-to-day use.

## Powering it

- Power the board **only** through the DC barrel jack on the **top edge**, marked **INPUT 5V 2A ONLY**, with a **5 V, centre-positive** supply rated **2 A or more**. Six cells at about 300 mA each draw roughly 1.9 A at most. Never use a 9 V, 12 V or other adapter.
- The USB-C port on the ESP32 module (bottom edge) powers only the ESP32 and display, **not** the chargers. Don't plug it in while the DC supply is connected (UNPLUG DC BEFORE USB). See [firmware.md](firmware.md#flashing-the-super-mini).

## Putting cells in

Connect each cell to a channel's screw terminal:

- **Top screw marked +** → the cell's **positive** end
- **Bottom screw marked –** → the cell's **negative** end

Charging **starts by itself** a second or two after you connect a cell. There is no start button. Take the cell out when you are done.

The board is built to isolate a reversed cell, but never rely on that. Check polarity every time.

## The OLED

The six channels are shown as a 2 × 3 grid: **CH1–CH3 on the left, CH4–CH6 on the right**.

| You see | Meaning |
|---|---|
| `3.92V` | The cell's voltage |
| `+` in the top-right corner of a box | Charging |
| `*` in the top-right corner of a box | Done: the cell reached its stop voltage |
| `--` | Nothing there: empty slot, a very low voltage (under 0.45 V), or a cell the board has isolated, for example a **reversed** cell |
| A rectangle around a box | This is the **selected** channel |
| Bottom line, e.g. `CH2 STOP 4.1V` | The selected channel's stop voltage |

When it powers up, the display first shows a splash screen for 2.5 seconds with the Wi-Fi name and address. The screen shows voltages only, not percentages. (Percentages appear on the web page.)

## The two buttons

| Button | What it does |
|---|---|
| **SELECT** | Moves the selection to the next channel: CH1 → CH2 → … → CH6 → CH1 |
| **SET** | Raises the selected channel's stop voltage by 0.1 V. After 4.2 V it wraps back to 3.5 V. **Hold** it to repeat quickly. |

Changes are saved automatically and remembered after power-off.

## Stop voltages

Each channel has its own **stop voltage** between **3.5 V and 4.2 V** in **0.1 V** steps. The default is **4.2 V**, a full charge.

- When a cell's voltage reaches its stop voltage, the ESP32 turns that channel's charger off and the display shows `*`.
- If the voltage later sags by more than about 0.08 V below the stop voltage, charging switches back on.
- You can only go **down** from 4.2 V. The TP4056 chips are built for 4.2 V cells and the firmware cannot raise that.
- Stopping a bit below full (for example at 4.1 V or lower) is a common way to be gentler on lithium cells, at the cost of some capacity.

## The web dashboard

1. Power the board.
2. On your phone or laptop, join the Wi-Fi network **Jojo-Charger**. The default password is **jojocharge**, which you should change in [config.h](firmware.md#wi-fi-settings-configh).
3. Open a browser and go to **http://192.168.4.1/**. No internet is needed.

You will see six cards, one per channel. They update about once a second. A small label at the top says whether the page is live or offline.

Each card shows:
- The channel name and a status label: **CHARGING**, **DONE** or **EMPTY**
- A battery icon that fills up, the **voltage** and an estimated **percentage**
- The **stop voltage** with **–** and **+** buttons and a slider
- A **Calibrate…** link (see below)

Tap a card to select it (the same as pressing SELECT). Changing the stop voltage on the page also updates the OLED, and the other way round.

The percentage is only an estimate from the cell's voltage. It reads a bit high while a cell is still charging. Do not use it to judge a cell's real capacity.

If you set `WIFI_STA_SSID` and `WIFI_STA_PASS` in config.h, the charger also joins your home network. The address it got is printed in the Serial Monitor as `STA http://…`.

## Serial commands

Connect the ESP32 to a computer with USB, open the Serial Monitor at **115200 baud**, and type one of these followed by Enter. (Unplug the DC supply first, or follow the notes in [firmware.md](firmware.md#flashing-the-super-mini).)

| Command | What it does |
|---|---|
| `status` or `s` | Prints all six voltages, stop voltages, states and calibration factors, plus the Wi-Fi address |
| `stop 3 3.8` | Sets channel 3's stop voltage to 3.8 V (values are rounded to 0.1 V and kept between 3.5 and 4.2) |
| `cal 1 4.12` | Calibrates channel 1 so the reading matches 4.12 V, the value you measured with a multimeter |

## Calibration

The board reads each cell through two 100 kΩ resistors that divide the voltage in half. Resistor tolerances (1 %) and the ESP32's analog input make the reading a little off. A one-time calibration per channel should bring it within about **±0.05 V**.

1. Put a cell in the channel. A partly charged cell is fine.
2. Measure the cell with a multimeter **right at that channel's screw terminals**.
3. Enter the multimeter reading either:
   - on the web page: tap **Calibrate…** on that card, type the reading, tap **Set**, or
   - in the Serial Monitor: `cal 1 4.12`
4. The correction is saved in the ESP32 and kept through resets.

Tips:
- For the best match, calibrate with a cell that is **not actively charging** (for example, set that channel's stop voltage to 3.5 V so a charged cell is "done"), because a charging cell reads slightly higher at the terminals than it does at rest.
- The web page only accepts readings from 2.5 V to 4.35 V and needs a cell inserted.
- The correction is limited to ±20 % or so (a factor between 0.80 and 1.25), which is far more than a normal board needs.

## Tips

- Stay close the first few times and check that the cells don't get hot.
- Take cells out once they show `*`, especially if they will sit for a long time. See the standby note in [design-notes.md](design-notes.md#known-limitations).
- Something odd? [troubleshooting.md](troubleshooting.md)
