#!/usr/bin/env python3
"""Cross-platform Pico helpers for spa-icy (Windows + macOS).

Used by the Makefile so the same commands work from either host OS.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = [
    "config.py",
    "servo.py",
    "laser.py",
    "toy.py",
    "wifi.py",
    "web.py",
    "main.py",
]
WWW_INDEX = ROOT / "www" / "index.html"
PREVIEW_PORT = int(os.environ.get("PREVIEW_PORT", "8765"))


def _python() -> str:
    return sys.executable


def _mpremote_cmd() -> list[str]:
    return [_python(), "-m", "mpremote"]


def _port() -> str:
    return os.environ.get("PORT", "auto")


def _run(args: list[str], check: bool = True) -> int:
    print("+", " ".join(args))
    result = subprocess.run(args, cwd=ROOT)
    if check and result.returncode != 0:
        raise SystemExit(result.returncode)
    return result.returncode


def cmd_deps(_: argparse.Namespace) -> None:
    _run([_python(), "-m", "pip", "install", "--upgrade", "mpremote"])


def cmd_check(_: argparse.Namespace) -> None:
    missing = [name for name in SRC if not (ROOT / name).is_file()]
    if not WWW_INDEX.is_file():
        missing.append("www/index.html")
    if missing:
        print("Missing source files:", ", ".join(missing), file=sys.stderr)
        raise SystemExit(1)
    _run([_python(), "-m", "py_compile", *SRC])
    print("Syntax OK.")


def cmd_devices(_: argparse.Namespace) -> None:
    _run(_mpremote_cmd() + ["devs"], check=False)


def _connect_prefix() -> list[str]:
    return _mpremote_cmd() + ["connect", _port()]


def cmd_deploy(_: argparse.Namespace) -> None:
    cmd_check(_)
    _run(_connect_prefix() + ["cp", *SRC, ":"])
    # Ensure www/ exists on device, then copy the UI.
    _run(_connect_prefix() + ["fs", "mkdir", ":www"], check=False)
    _run(_connect_prefix() + ["cp", "www/index.html", ":www/index.html"])
    _run(_connect_prefix() + ["reset"])
    print(f"Deployed to Pico (PORT={_port()}).")


def cmd_reset(_: argparse.Namespace) -> None:
    _run(_connect_prefix() + ["reset"])


def cmd_bootloader(_: argparse.Namespace) -> None:
    _run(_connect_prefix() + ["bootloader"])
    print("Pico is in UF2 bootloader mode — copy a .uf2 to the RPI-RP2 / RP2350 drive.")


def cmd_repl(_: argparse.Namespace) -> None:
    raise SystemExit(_run(_connect_prefix() + ["repl"], check=False))


def cmd_ls(_: argparse.Namespace) -> None:
    _run(_connect_prefix() + ["fs", "ls", ":"])


def cmd_clean(_: argparse.Namespace) -> None:
    removed = 0
    for path in ROOT.rglob("__pycache__"):
        shutil.rmtree(path, ignore_errors=True)
        removed += 1
    for path in ROOT.rglob("*.pyc"):
        try:
            path.unlink()
            removed += 1
        except OSError:
            pass
    print(f"Cleaned ({removed} paths).")


def cmd_info(_: argparse.Namespace) -> None:
    print(f"host OS     : {sys.platform}")
    print(f"python      : {_python()} ({sys.version.split()[0]})")
    print(f"PORT        : {_port()}")
    print(f"project root: {ROOT}")
    print("port examples:")
    print("  Windows -> set PORT=COM5")
    print("  macOS   -> set PORT=/dev/cu.usbmodem14101")
    print("  either  -> PORT=auto (default)")


class _PreviewState:
    """Simulates pan/tilt PWM + laser GPIO for local UI preview."""

    def __init__(self) -> None:
        self.running = True
        self.laser_on = True
        self.pan_deg = 90.0
        self.tilt_deg = 90.0
        self._pan_target = 120.0
        self._tilt_target = 70.0
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._animate, daemon=True)
        self._thread.start()

    def _animate(self) -> None:
        while True:
            with self._lock:
                if self.running:
                    self.pan_deg += (self._pan_target - self.pan_deg) * 0.08
                    self.tilt_deg += (self._tilt_target - self.tilt_deg) * 0.08
                    if abs(self.pan_deg - self._pan_target) < 0.4:
                        self._pan_target = 40 + (math.sin(time.time() * 0.37) + 1) * 50
                    if abs(self.tilt_deg - self._tilt_target) < 0.4:
                        self._tilt_target = 50 + (math.cos(time.time() * 0.29) + 1) * 40
                    # Occasional laser blink like the toy's off-chance pauses.
                    if int(time.time() * 2) % 17 == 0:
                        self.laser_on = False
                    elif int(time.time() * 2) % 17 == 2:
                        self.laser_on = True
            time.sleep(0.05)

    def _servo(self, pin: int, deg: float, min_deg: float, max_deg: float) -> dict:
        deg = max(min_deg, min(max_deg, deg))
        pulse = 500 + (deg / 180.0) * 2000
        duty = pulse / 20000.0
        return {
            "pin": pin,
            "deg": round(deg, 2),
            "pulse_us": int(round(pulse)),
            "freq_hz": 50,
            "duty": round(duty, 4),
            "min_deg": min_deg,
            "max_deg": max_deg,
        }

    def status(self) -> dict:
        with self._lock:
            return {
                "running": self.running,
                "pan": self._servo(0, self.pan_deg, 30, 150),
                "tilt": self._servo(1, self.tilt_deg, 40, 140),
                "laser": {
                    "pin": 2,
                    "on": self.laser_on,
                    "gpio": 1 if self.laser_on else 0,
                    "active_high": True,
                },
            }

    def start(self) -> None:
        with self._lock:
            self.running = True
            self.laser_on = True

    def stop(self) -> None:
        with self._lock:
            self.running = False
            self.laser_on = False
            self.pan_deg = 90.0
            self.tilt_deg = 90.0

    def toggle_laser(self) -> None:
        with self._lock:
            self.laser_on = not self.laser_on


def cmd_preview(_: argparse.Namespace) -> None:
    if not WWW_INDEX.is_file():
        print("Missing", WWW_INDEX, file=sys.stderr)
        raise SystemExit(1)

    state = _PreviewState()
    index_bytes = WWW_INDEX.read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            return

        def do_GET(self) -> None:
            if self.path.startswith("/api/status"):
                body = json.dumps(state.status()).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(index_bytes)))
            self.end_headers()
            self.wfile.write(index_bytes)

        def do_POST(self) -> None:
            if self.path.startswith("/start"):
                state.start()
            elif self.path.startswith("/stop"):
                state.stop()
            elif self.path.startswith("/laser"):
                state.toggle_laser()
            self.send_response(204)
            self.end_headers()

    server = ThreadingHTTPServer(("127.0.0.1", PREVIEW_PORT), Handler)
    url = f"http://127.0.0.1:{PREVIEW_PORT}/"
    print(f"Preview server with simulated PWM/GPIO at {url}")
    print("Ctrl+C to stop.")
    threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPreview stopped.")
    finally:
        server.server_close()


def cmd_help(_: argparse.Namespace) -> None:
    host = "windows" if sys.platform.startswith("win") else sys.platform
    print(f"spa-icy Pico 2 W targets (host: {host})")
    print("  make deps         Install mpremote")
    print("  make check        Syntax-check Python sources on the host")
    print("  make devices      List serial devices mpremote can see")
    print("  make deploy       Copy app files to the Pico and soft-reset")
    print("  make run          Alias for deploy")
    print("  make reset        Soft-reset (runs main.py if present)")
    print("  make bootloader   Put the Pico into UF2 bootloader mode")
    print("  make repl         Open the MicroPython REPL")
    print("  make ls           List files on the Pico")
    print("  make info         Show detected host Python / PORT")
    print("  make preview      Local UI + simulated realtime PWM/GPIO")
    print("  make clean        Remove host bytecode caches")
    print()
    print("Port overrides:")
    print("  Windows:  make PORT=COM5 deploy")
    print("  macOS:    make PORT=/dev/cu.usbmodem14101 deploy")
    print("  either:   make PORT=auto deploy   (default)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="spa-icy Pico host tooling")
    sub = parser.add_subparsers(dest="command", required=True)

    handlers = {
        "help": cmd_help,
        "deps": cmd_deps,
        "check": cmd_check,
        "devices": cmd_devices,
        "deploy": cmd_deploy,
        "run": cmd_deploy,
        "reset": cmd_reset,
        "bootloader": cmd_bootloader,
        "repl": cmd_repl,
        "ls": cmd_ls,
        "preview": cmd_preview,
        "clean": cmd_clean,
        "info": cmd_info,
    }
    for name, handler in handlers.items():
        p = sub.add_parser(name)
        p.set_defaults(func=handler)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
