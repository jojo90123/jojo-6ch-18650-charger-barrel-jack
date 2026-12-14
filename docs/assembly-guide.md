# Assembly guide

JLCPCB solders the 82 small surface-mount parts (if you ordered assembly, see [ordering-pcb.md](ordering-pcb.md)). This guide covers the parts **you** solder, in a sensible order, plus the multimeter checks to do before you put in any lithium cells.

Read [safety.md](safety.md) before you start.

![Top view of the board](images/ESP32_6ch_charger_top.png)

*The reference names in this guide (U9, SW1, J_CH1 and so on) are printed on the board next to each part. The picture [pcb_top_layout.png](images/pcb_top_layout.png) shows the same layout with labels.*

## Parts and tools for this stage

You need the hand-soldered parts from [bill-of-materials.md](bill-of-materials.md#parts-you-solder-by-hand), a soldering iron, solder, flux, tweezers and a multimeter.

> **Tip:** if you did not order assembly, you can still build the board, but it needs a hot-air station or reflow oven and a lot of experience: the TP4056 chips have an exposed pad underneath. For a first build, order the assembly.

## Part orientation cheat sheet

| Part | How to place it |
|---|---|
| **ESP32-C3 Super Mini (U9)** | Component side up, **USB-C connector pointing off the bottom edge** of the board. Its pin labels (0, 1, 2, 3, 4, 3V3, GND, 5V on one side; 21, 20, 10, 9, 8, 7, 6, 5 on the other) must line up with the labels printed on the board. |
| **OLED header (J_OLED)** | 4 pins in a row. The square pad is pin 1. Pin order on the board is **GND, VDD, SCK (SCL), SDA**, matching the silkscreen. |
| **OLED module** | Its four pins must be in the same order: **GND – VCC – SCL – SDA**. Some OLED modules sell with **VCC – GND – SCL – SDA** instead. Check the tiny labels on your module before plugging it in. A swapped order will not work and can damage the display. |
| **Screw terminals (J_CH1 to J_CH6)** | Wire openings face the **outside edge** of the board. Each terminal is marked **+** (top screw, cell positive) and **–** (bottom screw, GND). |
| **Electrolytic capacitor C1** | Polarized. The **+** marking on the silkscreen goes to the longer leg. The stripe on the can marks the negative leg. |
| **Ceramic capacitors C12, C36, C45** | Not polarized, either way is fine. |
| **Buttons SW1 (SELECT), SW2 (SET)** | Press-fit flat on the board, all four legs through the holes. |
| **TP4056 chips (U1 to U6), AO3401A and MMBT3904 transistors, BAT54S** | Placed by JLCPCB. If you ever rework one, match its pin-1 dot or notch with the silkscreen. The BAT54S, AO3401A and MMBT3904 are not interchangeable with each other. |
| **Diodes D1 (SMBJ5.0A) and D2 (B5819W)** | Placed by JLCPCB. They are polarized: **D1's cathode (the band) goes to the 5 V rail**, and **D2's cathode (the band) faces the ESP32 side**. |
| **DC jack (J1)** | Right-angle, with the **plug opening facing off the top edge** of the board. Its three blade lugs go into the three slots. The board is marked **INPUT 5V 2A ONLY** and **+ CENTER** (centre pin = +). |
| **PTC fuse (F1)** | Not polarized. Sits next to C1; its leads are 5.1 mm apart. |
| **LEDs** | This board has **no LEDs of its own**. The TP4056 status pins are not connected. Charging is shown on the OLED and the web page. (The Super Mini has its own small blue LED; it may flicker, which is normal.) |

## Soldering order

Work from the shortest parts to the tallest so the board lies flat while you solder.

### 1. Look over the factory-assembled board

Before adding anything, use a magnifier to check the surface-mount parts: no bent or missing parts, no obvious solder bridges, especially on the six TP4056 chips and the two chips in the middle (U7, U8).

### 2. Ceramic capacitors C12, C36, C45

Put them in the three round pads at the top of the board next to the large capacitor. Solder, trim the leads.

### 3. PTC fuse F1

Place it in the two round holes next to the large capacitor footprint (C1). It is not polarized. Keep it flat and solder both leads.

### 4. DC jack J1

Use the right jack: see [the DC jack notes](bill-of-materials.md#the-dc-jack-j1). Push all three lugs fully into their slots with the plug opening facing off the **top** edge, then solder all three. The jack carries about 2 A, so make sure the joints are shiny and fully flowed.

### 5. Buttons SW1 and SW2

Both sit near the bottom middle. Push them in flat, solder all four legs each.

### 6. OLED header J_OLED

Solder the 1×4 header (or socket) in the lower-left corner, **square pad = GND**. Keep it straight: tack one pin, check, then solder the other three.

### 7. Capacitor C1

Mind the polarity (see the table). Solder and trim the leads.

### 8. Screw terminals J_CH1 to J_CH6

Three on the left edge and three on the right edge, with wire openings facing outward. Solder them all flat to the board.

### 9. Stop here: test the power before adding the ESP32

Go to [First power-up checks, part A](#a-before-the-esp32-is-installed). This protects your ESP32 if something went wrong during assembly.

### 10. Flash the ESP32 first (recommended)

It is much easier to program the ESP32-C3 Super Mini **before** it is soldered to the board. See [firmware.md](firmware.md). Plug the module into your computer by itself, flash it, and confirm that it works.

### 11. Solder the ESP32-C3 Super Mini (U9)

The module has castellated (half-hole) pads, so it is soldered flat on top of the board pads. It has no pin headers on this board.

1. Put a little flux on the board pads.
2. Place the module with the USB-C connector pointing to the bottom edge. Check that every pad on the module lines up with its pad on the board. The pad labels should match.
3. Solder one corner pad first, check alignment, then the pad on the opposite corner. Fix alignment now if needed.
4. Solder the remaining pads, adding just enough solder to form a small fillet. Don't leave bridges between neighbouring pads.
5. Look closely at every pad with the magnifier.

### 12. Plug in the OLED

Check the pin order twice (see above), then plug the OLED onto J_OLED. Keep clear of the lower-left mounting hole H3: use an **M3 screw head or standoff no wider than 5.5 mm** there, or raise the OLED on a taller header.

## First power-up checks

Do these in order. Stop and fix the problem if any step fails. Do **not** insert cells until every step passes.

### A. Before the ESP32 is installed

Set your multimeter to the **continuity / resistance** setting.

1. **Short check.** With **nothing plugged in**, measure between the two legs of C1 (the **5 V** rail and **GND**). It should **not** show a dead short (a near-0 Ω reading or a continuous beep). A reading that starts low and climbs is a capacitor charging, which is normal.
2. Visually check the DC jack solder joints (all three lugs) and the F1 solder joints.

Now set the meter to **DC volts** and plug a **5 V** DC supply (5.5 × 2.1 mm plug, **centre positive**) into the barrel jack on the **top** edge, marked **INPUT 5V 2A ONLY**. **Measure the supply's output with the meter first.** Never plug a 9 V, 12 V or any other adapter into this jack: the board has no over-voltage cut-off.

3. Measure between the legs of C1: expect about **5 V** (give or take a bit for the supply).
4. Nothing should get hot. Touch-test the PTC fuse (F1), the TVS diode (D1) and the six TP4056 chips briefly: they should be cool.
5. If you measure 0 V, see [troubleshooting.md](troubleshooting.md#the-board-has-no-power).

Unplug the DC supply.

### B. After the ESP32 and OLED are installed

Remember: **never connect the DC supply and the ESP32's own USB at the same time** the first time (the board says UNPLUG DC BEFORE USB). Power the board from the DC jack.

1. Plug in the 5 V DC supply at the top.
2. Measure the 3.3 V rail. Put the probes on both legs of C3 or C4 (the small capacitors above the buttons). Expect about **3.3 V**.
3. The OLED should light up and show the splash screen: **JOJO CHARGER / 6-ch 18650 / AP Jojo-Charger / 192.168.4.1**. After 2.5 seconds it switches to a grid of six boxes with "--" (no cells).
4. On your phone, look for the Wi-Fi network **Jojo-Charger** (see [using-the-charger.md](using-the-charger.md)).

If the OLED stays blank, check its pin order first.

### C. Your first cell

Use **one** cell that is half charged or more, in good condition, and stay with the board.

1. Before connecting, measure the cell's voltage with your multimeter. It should be between roughly 3.0 V and 4.2 V.
2. Connect the cell to **CH1**: **cell + to the top screw (+)**, **cell – to the bottom screw (–)**.
3. Within a couple of seconds the OLED should show **CH1** with the voltage and a **+** sign (charging).
4. Measure the voltage at the screw terminals with the meter and compare it to the display. Small differences are normal: you can fix them with [calibration](using-the-charger.md#calibration).
5. Optional: with the meter set to measure DC current (10 A or 200 mA range depending on your meter), put it in series with the cell's positive wire. A partly empty cell should draw roughly **0.3 A** (the 3.9 kΩ resistor sets this at about 300 mA). It falls toward the end of charging.
6. Watch the cell for the first few minutes. It should not get hot.

If a cell is accidentally connected backwards, the board is built to isolate it, and the display will show "--". Disconnect it anyway. See [safety.md](safety.md).

Repeat for the other channels one at a time. Then go to [using-the-charger.md](using-the-charger.md).
