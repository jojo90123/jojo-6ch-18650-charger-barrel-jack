# Safety

> [!CAUTION]
> **5 V ONLY. Do not plug in a 9 V, 12 V, 19 V laptop or any higher-voltage adapter.**
> **This board has no over-voltage cut-off and no reverse-polarity protection.** A higher voltage will damage the ESP32 and the charger chips, and may damage the batteries. **Lithium cells can catch fire.**
> **Use a 5 V, 2–3 A, 5.5 × 2.1 mm centre-positive adapter, and check the label before plugging in.** Many barrel-jack adapters look identical but are 9 V or 12 V. If you are not sure, measure the adapter with a multimeter first.

Lithium-ion cells store a lot of energy. A damaged, overcharged or shorted cell can get very hot, vent gas, catch fire or explode. This is a hobby project that is **provided as-is, with no warranty** (see the [license](../LICENSE)). You are responsible for building and using it safely.

## Before you charge anything

- **Treat a new build as unproven.** Test with **one** good cell first and stay beside it. No published test results exist yet for this design.
- **Use a fire-safe place** while charging: a hard, non-flammable surface, away from anything that burns. A metal tray or ceramic tile is common.
- **Never leave charging cells unattended**, and never charge overnight on a new build.
- **Have a smoke detector** nearby.
- **Use only single-cell lithium-ion 18650 cells with a 4.2 V full-charge voltage.** Do not use LiFePO4, NiMH or other chemistries.
- **Check polarity every time.** The top screw of each channel is **+**. The board is built to isolate a reversed cell, but a reversed cell must be removed immediately.
- **Inspect cells.** Never charge a cell that is dented, swollen, leaking, hot, has a torn wrap, or has been dropped hard.
- **Be careful with very low cells.** If a cell has sat deeply discharged (for example below about 2.5 V) it may be damaged, and charging it can be dangerous. The firmware shows cells below 0.45 V as `--`, which means "treated as empty". Don't try to revive those.
- **Beware of cheap or "fake-capacity" cells** and rewrapped cells of unknown origin.
- **Watch the temperature.** If a cell or a charger chip is too hot to touch comfortably, disconnect the power.
- **Don't let loose cells touch metal** or each other when carrying them.

## What the board does and does not protect

**It does:**
- Open its PTC fuse (F1, 2.5 A hold / 5 A trip) if the input draws too much current, and clip short voltage spikes with a 5 V TVS diode (D1, SMBJ5.0A).
- Isolate a cell connected backwards (per-channel AO3401A / MMBT3904 circuit).
- Limit each channel to about **300 mA** and terminate each charge at the TP4056's 4.2 V limit.
- Let you stop each channel earlier (3.5 V to 4.2 V) in firmware.

**It does not:**
- Add protection circuitry (like a DW01-type protector) to the cell itself. It is a charger, not a battery management board. Protection inside a cell's own pack is up to the cell.
- Protect against faulty or fake cells, a cell connected to the wrong channel wiring, or a short between wires.
- Monitor cell temperature. The charger chips' TEMP pin is tied to ground on this board, so no cell temperature sensor is used.
- Report the TP4056's own charge status to the ESP32 (those pins are not connected). The display works from voltage alone.
- Keep working as a safety layer if you modify the firmware or hardware.
- **Cut off a wrong or too-high input voltage.** The TVS diode and PTC fuse are not an over-voltage cut-off: a 9 V or 12 V adapter can overheat D1 and damage the board. Use **5 V only**.
- Protect against a reversed-polarity supply. There is no dedicated circuit for it. Use a centre-positive plug only.
- Protect the ESP32's own USB-C jack. It is **not** behind the fuse or the TVS diode.

## Electrical limits

| | |
|---|---|
| Power jack (top edge) | **5 V DC only**, 5.5 × 2.1 mm plug, **centre positive**. Board marking: INPUT 5V 2A ONLY. A supply rated 2 A or more is needed. |
| Over-voltage cut-off | **none** (SMBJ5.0A TVS diode clips spikes only) |
| Input fuse | PTC, 2.5 A hold / 5 A trip, 30 V |
| DC jack rating | Some generic DC-005 jacks are only rated 0.5 A. Use one rated 2–3 A. |
| Charge current | about 300 mA per channel, 6 channels |
| Cell stop voltage | 3.5 V to 4.2 V in firmware |
| ESP32's own USB-C | 5 V only, unplug the DC supply before using it |

## Handling and soldering

- Solder in a ventilated room. Wash your hands after handling solder.
- Never short a cell with tools or jewelry.
- Never connect any voltage other than 5 V to the board's DC jack or the ESP32's USB-C port. Measure an unknown adapter with a multimeter first, and check its plug polarity (centre positive).
- Don't connect the DC supply and the ESP32's own USB-C at the same time (also printed on the board: **UNPLUG DC BEFORE USB**).
- Don't poke a multimeter's probes across the board while it is charging; a slip can short a pad.

## If something goes wrong

1. **Unplug the DC power first** if it is safe to reach.
2. Do not touch a swelling, hissing or smoking cell with bare hands.
3. Move away and call your local emergency services if there is any fire. Follow local fire-safety guidance for lithium batteries.
4. Dispose of damaged cells at a battery recycling collection point. Never put them in household trash.

Please report anything unsafe in the [issue tracker](https://github.com/jojo90123/jojo-6ch-18650-charger-barrel-jack/issues) so the design can be improved.
