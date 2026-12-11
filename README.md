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
| Optional PCA9685 PWM driver | I2C on **GP4/GP5**; pan/tilt on driver channels (see config) |
| Common ground | Pico GND ↔ servo supply GND |

**Wiring:** step-by-step diagrams, GPIO vs PCA9685, laser transistor circuit, and troubleshooting → **[docs/wiring.md](docs/wiring.md)**.

Default config uses a **PCA9685** board: **`PAN_CHANNEL` / `TILT_CHANNEL`** on the driver, **GP2** laser, **GP4/5** I2C. Set `SERVO_BACKEND = "gpio"` for direct **GP0/GP1** servos.

**Safety:** never aim at eyes (yours or the cats). End play with a real toy/treat so the chase resolves.

## Software (MicroPython)

Host coding works from **Windows or macOS**. The Makefile calls `tools/pico_host.py`, so the same targets behave on both.

### Host prerequisites

| | Windows | macOS |
|--|---------|-------|
| Python 3 | python.org / Store / `winget` | Xcode CLT / Homebrew (`brew install python`) |
| make | Scoop (`scoop install make`) or Git for Windows | Xcode CLT (`xcode-select --install`) |
| Serial port | `COM5`, etc. | `/dev/cu.usbmodem…` |

1. Copy [`.env.example`](.env.example) to **`.env`** and set your **2.4 GHz** Wi‑Fi SSID and password (optional; `.env` is not committed).
2. Plug in the Pico. If it has no MicroPython yet, hold **BOOTSEL** while plugging in USB so **RP2350** appears as a USB drive.
3. One-shot bring-up from the repo root:

```bash
make setup
```

`make setup` creates `.venv`, downloads the official [Pico 2 W MicroPython](https://micropython.org/download/RPI_PICO2_W/) `.uf2` into `.firmware/`, flashes it when the bootloader drive is mounted, then deploys `spa-icy`.

Day-to-day after that:

```bash
make info            # live Pico IP over USB (also cached in .pico_ip)
make status
make deploy

# if auto port detect fails:
make PORT=COM5 deploy                      # Windows
make PORT=/dev/cu.usbmodem14101 deploy     # macOS

make repl
make preview         # local UI with simulated realtime PWM/GPIO
```

No Make? Bootstrap the venv once, then use it:

```bash
python tools/pico_host.py deps             # Windows — creates .venv
python3 tools/pico_host.py deps            # macOS
.venv/Scripts/python tools/pico_host.py deploy    # Windows
.venv/bin/python tools/pico_host.py deploy      # macOS
```

To drop the venv: `make clean-venv`

Or copy everything under `src/` (plus generated `secrets.py`) with Thonny if you prefer a GUI.

4. After reset, it starts chasing if `AUTO_START = True`.
5. On your LAN, open `http://<pico-ip>/` (the REPL also prints the IP).

### Web controls

- **Start** — roam with laser inside the play area
- **Stop** — laser off, servos center
- **Toggle laser** — on/off without stopping the run state
- **Tap the floor view** — aim the laser there (stops auto chase until you press Start again)
- **Set left / right / top / bottom** — save a boundary from the **current** laser position (stored on the Pico as `bounds.json` until you **Reset bounds**)

### Wi‑Fi credentials

| File | Role |
|------|------|
| `.env` | On your PC/Mac only — **gitignored** — `WIFI_SSID`, `WIFI_PASSWORD` |
| `secrets.py` | Generated on deploy, copied to the Pico — **gitignored** on the host |
| `src/config.py` | Pins, motion, hostname; imports `secrets` on the board when present |

```bash
cp .env.example .env   # then edit .env
make deploy
```

### Useful `src/config.py` knobs

- `STEP_DEG` / `STEP_DELAY_MS` — how snappy the roam feels  
- `PAUSE_MIN_MS` / `PAUSE_MAX_MS` — dwell between moves  
- `LASER_OFF_CHANCE` — occasional “where’d it go?” pauses  
- Pin numbers if you rewire  

## Project layout

```
docs/                  wiring guide (markdown)
src/                   MicroPython firmware (deployed to Pico root)
  config.py            pins, limits, Wi-Fi + secrets import
  main.py              boot / loop
  servo.py / laser.py  hardware helpers
  toy.py / wifi.py / web.py
  www/index.html       phone UI + realtime PWM/GPIO viz
tools/pico_host.py     deploy + local preview server
Makefile               Windows/macOS targets
requirements-host.txt  mpremote pin for .venv
```

## License

Personal / pet-toy project — use freely at home.
