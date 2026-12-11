# Wiring guide — Pico 2 W, servos, and laser

This guide matches the default pins in [`src/config.py`](../src/config.py). Use it for **E-flite EFLRS75**, **Hitec HS-55**, or similar 7.5–9 g sub-micro servos on a pan-tilt bracket.

## What you need

| Part | Why |
|------|-----|
| Raspberry Pi **Pico 2 W** | Runs MicroPython, Wi‑Fi web UI |
| 2× sub-micro servos | Pan (base) and tilt (laser mount) |
| Laser source | KY-008-style 5 V module **or** LED from a cheap pointer pen |
| 5 V power for servos | USB buck module, wall adapter, or power bank — **not** Pico 3V3 |
| Breadboard + jumpers | Bench test before you mount anything |
| NPN transistor **or** logic-level N-MOSFET | Switches laser current; do not drive the laser directly from GPIO |
| Resistors | Base/gate resistor (see laser section) |
| Optional 100–470 µF cap | Across servo 5 V and GND reduces brownouts |

**Pico power:** USB to the Pico is fine for logic. Servos need their own 5 V rail.

## Choose a servo backend

Set **`SERVO_BACKEND`** in [`src/config.py`](../src/config.py):

| `SERVO_BACKEND` | Use when |
|-----------------|----------|
| `"gpio"` | Pan/tilt PWM wired directly to **GP0** / **GP1** (default bench setup in older docs). |
| `"pca9685"` | Lonely Binary (or other) **PCA9685** 16-channel I2C driver — **current project default**. |

Pan/tilt **channels** (`PAN_CHANNEL`, `TILT_CHANNEL`) or **GPIO pins** (`PAN_PIN`, `TILT_PIN`) are independent of the laser pin.

## Pin map — direct GPIO servos (`SERVO_BACKEND = "gpio"`)

| Function | Pico pin | `src/config.py` |
|----------|----------|-------------|
| Pan servo signal (PWM) | **GP0** | `PAN_PIN = 0` |
| Tilt servo signal (PWM) | **GP1** | `TILT_PIN = 1` |
| Laser enable (GPIO) | **GP2** | `LASER_PIN = 2` |
| Common ground | **GND** | Tie to servo supply GND |

## Pin map — PCA9685 driver (`SERVO_BACKEND = "pca9685"`)

| Function | Connect to | `src/config.py` |
|----------|------------|-----------------|
| I2C data | **GP4** → PCA9685 **SDA** | `PCA9685_SDA_PIN = 4` |
| I2C clock | **GP5** → PCA9685 **SCL** | `PCA9685_SCL_PIN = 5` |
| I2C logic power | **3V3** → PCA9685 **VCC** (logic, not motor rail) | |
| Driver ground | **GND** → PCA9685 **GND** | |
| Enable outputs | **GND** → PCA9685 **OE** | Tie low so PWM outputs are active |
| Pan servo signal | PCA9685 **PWM0** (or your channel) | `PAN_CHANNEL = 0` |
| Tilt servo signal | PCA9685 **PWM1** | `TILT_CHANNEL = 1` |
| Servo +5 V | External supply → PCA9685 **V+** terminal | Servo reds to **V+** bus |
| Laser enable | **GP2** → transistor (unchanged) | `LASER_PIN = 2` |
| Pico 5 V (optional) | PCA9685 **V+** → Pico **VBUS** | See power section below |

Default I2C address is **0x40** (`PCA9685_I2C_ADDR`). Some boards expose **A0–A5** jumpers to change it.

```text
  External 5V ──────► PCA9685 V+  ─── servo red (+) ×2
                      │
                      ├──► Pico VBUS (optional — power Pico from same 5V rail)
  GND bus ◄───────────┴──► Pico GND, PCA9685 GND, servo black (−), PSU −

  Pico 3V3 ───────────────► PCA9685 VCC (I2C logic)
  Pico GP4 ───────────────► SDA
  Pico GP5 ───────────────► SCL
  Pico GND ───────────────► OE

  Servo signal (pan)  ◄──── PWM0  (PAN_CHANNEL)
  Servo signal (tilt) ◄──── PWM1  (TILT_CHANNEL)
  Laser switch      ◄──── GP2
```

**Powering the Pico from the PCA9685 board:** Feed a solid **5 V** (≥ **2 A** recommended: Pico 2 W Wi‑Fi + two micro servos) into the driver **V+** / **GND** terminals. Connect **V+** to Pico pin **VBUS** (pin 39) and share **GND**. You can omit USB once this works, or keep USB for serial only if your supply back-feeds VBUS safely — **do not** plug USB from a PC and **VBUS** from another 5 V supply at the same time unless you know they are the same rail.

Servo **red** and **black** still go to the driver’s **V+** / **GND** screw terminals; only the **yellow/white signal** wire goes to the labeled **PWM** pin for each channel.

GPIO numbers are the silkscreen labels on the Pico edge (`GP0`, `GP1`, …).

**Official Pico 2 W pinout** (board edge labels, power pins, PWM-capable GPIO):

- [Raspberry Pi Pico 2 W pinout diagram (PDF)](https://pip-assets.raspberrypi.com/categories/1088-raspberry-pi-pico-2-w/documents/RP-008305-DS-1-pico-2-w-pinout.pdf)
- [Pico 2 W product docs](https://pip.raspberrypi.com/categories/1088-raspberry-pi-pico-2-w) (pinout, datasheet, schematic)

Avoid using **GPIO23–GPIO25** and **GPIO29** on Pico 2 W — they are tied to the wireless module. **GP0–GP2** used here are general-purpose and support PWM.

## Power and grounds (read this first)

```text
                    ┌─────────────────┐
   USB 5V ─────────►│  Pico 2 W       │
   (or PC)          │  3V3 = logic    │
                    │  GND ───────┬───┼──► COMMON GROUND BUS
                    └──────┬─────┘   │
                           │         │
                    GP0 ───┼──► pan signal
                    GP1 ───┼──► tilt signal
                    GP2 ───┼──► laser switch (transistor)
                           │
   External 5V ────────────┼──► servo red (+)
   supply                 │
                           ├──► servo red (+)  (both servos)
                           │
   COMMON GROUND BUS ◄─────┴──► servo black/brown (−)
                           └──► laser module GND (if separate)
```

**Rule:** Every supply and the Pico **must share one ground**. Connect Pico **GND** to the negative side of the servo 5 V supply.

**Do not** connect servo **red** wires to the Pico **VBUS** or **3V3** pin for two moving servos — they can draw enough current to reset the board.

## Servos

### Wire colors (typical)

| Wire | Role | Connect to |
|------|------|------------|
| Red / orange | +5 V | External **5 V** positive |
| Brown / black | Ground | **GND** bus |
| Yellow / white / orange (signal) | PWM command | **GP0** (pan) or **GP1** (tilt) |

Servos expect ~50 Hz PWM with pulse widths about **500–2500 µs** (already set in `src/config.py`).

### Mechanical roles

1. **Pan servo** — bolts to the base; rotates the whole tilt stage left/right.
2. **Tilt servo** — on the pan horn; aims the laser up/down.

Mount the laser on the **tilt** horn so it moves with tilt. Route wires so they do not snag at full travel.

### Bench test (no laser yet)

1. Power servos from 5 V; common GND with Pico.
2. Signal pan → **GP0**, tilt → **GP1**.
3. Deploy firmware and watch motion, or use Thonny to send test PWM.
4. Adjust `PAN_MIN_DEG` / `PAN_MAX_DEG` / `TILT_*` in `src/config.py` so software stops before mechanical hard limits.

## Laser

Use a **low-power** red dot module or pen LED — not a high-power “burning” laser.

### Option A — KY-008-style module (easiest)

Many boards expose **GND**, **5 V**, and a **signal** pin. If yours switches on **high** signal:

1. Module **5 V** → servo 5 V rail (if current is modest) or separate 5 V.
2. Module **GND** → ground bus.
3. Module **signal** → transistor circuit below (recommended) **or** signal → **GP2** only if the module draws tiny current and has onboard regulation (many kits still prefer a transistor).

Firmware assumes **active-high** enable on **GP2** (`laser.py`).

### PCA9685 PWM0 — digital on/off (`LASER_SWITCH_MODE = "digital"`)

The **V+** pin on each channel screw terminal is the **same 5 V feed** as the driver board — it does **not** switch off in software. The **PWM / SIG** pin is what the chip toggles.

For a bright laser that needs real supply current (not dimming through a 50 Hz PWM signal wire):

1. **Laser (+)** → channel **V+** on **PWM0** (or the board’s main **V+** bus).
2. **Laser (−)** → **drain** of a **logic-level N-MOSFET** (e.g. 2N7000, IRLZ44N).
3. MOSFET **source** → **GND**.
4. **PWM0 SIG** → MOSFET **gate** through **100 Ω–1 kΩ** (optional 100 kΩ gate→GND bleed).

Set `LASER_BACKEND = "pca9685"`, `LASER_CHANNEL = 0`, and `LASER_SWITCH_MODE = "digital"` in `src/config.py`. Firmware drives **full on** vs **release** (output off) — no dimming.

Do **not** put the laser diode directly across V+ and SIG without a transistor; the PCA9685 channel cannot source enough current for most modules.

### Option B — Salvage a pointer pen

Pen guts usually include a laser diode and some resistor/driver inside the button circuit.

1. Identify **+** and **−** to the diode (multimeter / known pen layout).
2. **Keep** any existing current-limiting resistor when possible.
3. Switch the **low side** (ground return) with a transistor — do not connect the diode directly to **GP2**.

### Recommended switch circuit (NPN, low-side)

Good parts: **2N2222**, **2N3904**, or a **logic-level N-MOSFET** (e.g. IRLZ44N, 2N7000) if you prefer MOSFET.

**NPN example (laser negative switched to GND):**

```text
GP2 ──[ 1 kΩ ]──┬── B (2N2222)
                │
       E ───────┴──► GND
       C ─────────► laser (−)     laser (+) ──► 5V (via existing limit resistor)
```

- **GP2 HIGH** → transistor on → laser on (for active-high in code).
- If the laser stays on when idle, check wiring or set `active_high=False` in `laser.py` and invert hardware accordingly.

**Flyback / reverse polarity:** cheap modules often include what they need; bare diodes from pens are low power. Still avoid hot-plugging reverse polarity.

## Assembly order

1. **Solder or pin** headers on the Pico if needed; flash MicroPython.
2. **Breadboard** pan servo: 5 V, GND, GP0 — confirm it moves.
3. Add **tilt** servo on GP1.
4. Mount servos on the printed pan-tilt bracket; recheck range with `src/config.py` limits.
5. Add **laser + transistor** on GP2; test with the web **Toggle laser** before full auto chase.
6. **Strain-relief** wires; keep USB and servo power leads where cats cannot chew them.

## USB and Wi‑Fi

- Keep USB connected for power and serial debug during bring-up.
- For a permanent install, a 5 V adapter can feed a **powered USB hub** or a 5 V rail split: one branch to Pico (via USB or 5 V → VBUS if you know what you are doing), one to servos — **grounds tied together**.
- Copy `.env.example` to `.env`, set `WIFI_SSID` / `WIFI_PASSWORD` (2.4 GHz network), then `make deploy`.

## Safety

- **Never** aim the beam at eyes (people or pets). Point at floor/walls only.
- Supervise play; do not leave the toy running unattended.
- End sessions with a real toy or treat so the chase “ends.”
- Unplug or use **Stop** on the web UI when not in use.

## Troubleshooting

| Symptom | Things to check |
|---------|------------------|
| Pico resets when servos move | Servos on external 5 V? Shared GND? Add cap on 5 V/GND? |
| Servo jitters / hums | Weak supply; separate servo power from Pico USB if needed |
| Servo only twitches | Wrong pin; signal on PWM-capable GP0/GP1; ground missing |
| Laser always on | Transistor wired wrong; try `active_high` / wiring swap |
| Laser never on | GP2 → base resistor; transistor orientation; laser polarity |
| Wi‑Fi works, no motion | `AUTO_START`, web **Start**, or servos unplugged |

## Custom wiring

Edit **`src/config.py`** and redeploy with `make deploy`.

**GPIO servos:**

```python
SERVO_BACKEND = "gpio"
PAN_PIN = 0
TILT_PIN = 1
LASER_PIN = 2
```

**PCA9685 (example: pan on channel 2, tilt on channel 3):**

```python
SERVO_BACKEND = "pca9685"
PAN_CHANNEL = 2
TILT_CHANNEL = 3
PCA9685_SDA_PIN = 4
PCA9685_SCL_PIN = 5
PCA9685_I2C_ADDR = 0x40
LASER_PIN = 2
```

## Related docs

- [README](../README.md) — software, deploy, web UI  
- [micropython.org/download](https://micropython.org/download/) — Pico 2 W firmware  