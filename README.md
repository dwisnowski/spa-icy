# spa-icy

Pan-tilt laser toy for spicy kitties, running on a **Raspberry Pi Pico 2 W**.

Two sub-micro servos (E-flite EFLRS75 / Hitec HS-55 class) aim a laser while the Pico wanders it around. With Wi-Fi credentials set, a tiny phone-friendly web page can start, stop, or toggle the laser.

## Hardware

| Piece | Notes |
|--------|--------|
| Raspberry Pi Pico 2 W | Firmware target |
| 2× EFLRS75 (or HS-55) | Pan + tilt |
| Laser module / pointer LED | Prefer a low-power module; switch with a transistor |
| 5 V supply for servos | **Do not** power servos from the Pico 3V3 pin |
| Common ground | Pico GND ↔ servo supply GND |

### Default wiring

| Signal | Pico pin |
|--------|----------|
| Pan servo PWM | **GP0** |
| Tilt servo PWM | **GP1** |
| Laser enable | **GP2** |
| Servo power | External **5 V** |
| All grounds | Tied together |

Servo signal wires go to the Pico; servo red wires go to the 5 V pack/adapter. Laser: GPIO → resistor → NPN/MOSFET base/gate → laser low-side switch (keep any current-limiting already in the module/pen).

**Safety:** never aim at eyes (yours or the cats). End play with a real toy/treat so the chase resolves.

## Software (MicroPython)

Host coding works from **Windows or macOS**. The Makefile calls `tools/pico_host.py`, so the same targets behave on both.

### Host prerequisites

| | Windows | macOS |
|--|---------|-------|
| Python 3 | python.org / Store / `winget` | Xcode CLT / Homebrew (`brew install python`) |
| make | Scoop (`scoop install make`) or Git for Windows | Xcode CLT (`xcode-select --install`) |
| Serial port | `COM5`, etc. | `/dev/cu.usbmodem…` |

1. Flash **MicroPython for Pico 2 W** from [micropython.org/download](https://micropython.org/download/) (RP2350 / Pico 2 W build).
2. From the repo root: `make deps`
3. Edit `config.py` (Wi‑Fi + angle limits), plug in the Pico, then:

```bash
make info
make devices
make deploy

# if auto port detect fails:
make PORT=COM5 deploy                      # Windows
make PORT=/dev/cu.usbmodem14101 deploy     # macOS

make repl
make preview         # local UI with simulated realtime PWM/GPIO
```

No Make? Same thing via Python:

```bash
python tools/pico_host.py deploy           # Windows
python3 tools/pico_host.py deploy          # macOS
```

Or copy the `.py` files with Thonny if you prefer a GUI.

4. After reset, it starts chasing if `AUTO_START = True`.
5. On your LAN, open `http://<pico-ip>/` (the REPL also prints the IP).

### Web controls

- **Start** — roam with laser
- **Stop** — laser off, servos center
- **Toggle laser** — on/off without stopping the run state

### Useful `config.py` knobs

- `STEP_DEG` / `STEP_DELAY_MS` — how snappy the roam feels  
- `PAUSE_MIN_MS` / `PAUSE_MAX_MS` — dwell between moves  
- `LASER_OFF_CHANCE` — occasional “where’d it go?” pauses  
- Pin numbers if you rewire  

## Project layout

```
Makefile            Windows/macOS targets
tools/pico_host.py  deploy + local preview server
www/index.html      phone UI + realtime PWM/GPIO viz
config.py           pins, limits, Wi-Fi
servo.py            PWM servo helper
laser.py            GPIO laser helper
toy.py              random roam + easing
wifi.py             STA join
web.py              HTTP UI + /api/status
main.py             boot / loop
```

## License

Personal / pet-toy project — use freely at home.
