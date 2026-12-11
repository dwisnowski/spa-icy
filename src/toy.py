"""Pan-tilt laser chase patterns for spicy kitties."""

import random
import time

import bounds
import config
from laser import create_laser
from servo import create_servo


def _pan_output():
    if (config.SERVO_BACKEND or "gpio").lower() == "pca9685":
        return config.PAN_CHANNEL
    return config.PAN_PIN


def _tilt_output():
    if (config.SERVO_BACKEND or "gpio").lower() == "pca9685":
        return config.TILT_CHANNEL
    return config.TILT_PIN


class CatToy:
    def __init__(self):
        bounds.load()
        eff = bounds.effective()
        self.pan = create_servo(
            _pan_output(),
            min_deg=eff["pan_min"],
            max_deg=eff["pan_max"],
        )
        self.tilt = create_servo(
            _tilt_output(),
            min_deg=eff["tilt_min"],
            max_deg=eff["tilt_max"],
        )
        self.laser = create_laser()
        self.running = False
        self._manual_move = False
        self._on_wait = None
        self.pan.center()
        self.tilt.center()

    def _apply_limits(self):
        eff = bounds.effective()
        self.pan.set_limits(eff["pan_min"], eff["pan_max"])
        self.tilt.set_limits(eff["tilt_min"], eff["tilt_max"])

    def set_wait_hook(self, callback):
        """Optional callback polled during sleeps so Wi-Fi UI stays responsive."""
        self._on_wait = callback

    def _wait_ms(self, ms, allow_manual=False):
        end = time.ticks_add(time.ticks_ms(), ms)
        while time.ticks_diff(end, time.ticks_ms()) > 0:
            if self._on_wait:
                self._on_wait()
            if not self.running and not (allow_manual and self._manual_move):
                return False
            time.sleep_ms(20)
        return self.running or (allow_manual and self._manual_move)

    def stop(self):
        self.running = False
        self._manual_move = False
        self.laser.off()
        self.pan.release()
        self.tilt.release()

    def start(self):
        self.running = True
        self._manual_move = False

    def aim_at(self, pan_deg, tilt_deg):
        """Manual aim: stop chase, keep laser on, ease to target."""
        self.running = False
        self._manual_move = True
        self.laser.on()
        eff = bounds.effective()
        pan_deg = max(eff["pan_min"], min(eff["pan_max"], float(pan_deg)))
        tilt_deg = max(eff["tilt_min"], min(eff["tilt_max"], float(tilt_deg)))
        self._ease_to(pan_deg, tilt_deg, manual=True)
        self._manual_move = False

    def aim_at_canvas(self, x_norm, y_norm):
        pan_deg, tilt_deg = bounds.canvas_to_degrees(x_norm, y_norm)
        self.aim_at(pan_deg, tilt_deg)
        return pan_deg, tilt_deg

    def set_bound(self, edge):
        eff_axis = {
            "left": ("pan", "min"),
            "right": ("pan", "max"),
            "top": ("tilt", "max"),
            "bottom": ("tilt", "min"),
        }
        spec = eff_axis.get((edge or "").lower())
        if not spec:
            raise ValueError("edge")
        axis, _ = spec
        value = self.pan.read() if axis == "pan" else self.tilt.read()
        bounds.set_edge(edge, value)
        self._apply_limits()

    def reset_bounds(self):
        bounds.clear()
        self._apply_limits()

    def _axis_output(self, axis):
        name = (axis or "").lower()
        if name == "pan":
            return self.pan
        if name == "tilt":
            return self.tilt
        if name == "laser":
            return self.laser
        raise ValueError("axis")

    def set_axis_pulse(self, axis, pulse_us):
        """Manual PWM (stops chase). pulse_us=0 releases that output."""
        self.running = False
        self._manual_move = False
        name = (axis or "").lower()
        out = self._axis_output(name)
        pulse = float(pulse_us)
        if pulse <= 0:
            if name == "laser":
                out.off()
            else:
                out.release()
            return 0
        return out.set_pulse_us(pulse)

    def release_axis(self, axis):
        self.running = False
        self._manual_move = False
        out = self._axis_output(axis)
        if axis == "laser":
            out.off()
        else:
            out.release()

    def status(self):
        """Realtime pan/tilt PWM + laser GPIO snapshot for the web UI."""
        return {
            "running": self.running,
            "servo_backend": (config.SERVO_BACKEND or "gpio").lower(),
            "pwm_period_us": int(1_000_000 / config.SERVO_FREQ_HZ),
            "pan": self.pan.status(),
            "tilt": self.tilt.status(),
            "laser": self.laser.status(),
            "bounds": bounds.status_payload(),
        }

    def _ease_to(self, pan_target, tilt_target, manual=False):
        while self.running or manual:
            pan = self.pan.read()
            tilt = self.tilt.read()
            dp = pan_target - pan
            dt = tilt_target - tilt
            if abs(dp) <= config.STEP_DEG and abs(dt) <= config.STEP_DEG:
                self.pan.write(pan_target)
                self.tilt.write(tilt_target)
                return
            if abs(dp) > config.STEP_DEG:
                pan += config.STEP_DEG if dp > 0 else -config.STEP_DEG
            else:
                pan = pan_target
            if abs(dt) > config.STEP_DEG:
                tilt += config.STEP_DEG if dt > 0 else -config.STEP_DEG
            else:
                tilt = tilt_target
            self.pan.write(pan)
            self.tilt.write(tilt)
            if not self._wait_ms(config.STEP_DELAY_MS, allow_manual=manual):
                return

    def _random_target(self):
        eff = bounds.effective()
        return (
            random.uniform(eff["pan_min"], eff["pan_max"]),
            random.uniform(eff["tilt_min"], eff["tilt_max"]),
        )

    def tick(self):
        """Run one roam segment. Call repeatedly while self.running."""
        if not self.running:
            return

        if random.randrange(config.LASER_OFF_CHANCE) == 0:
            self.laser.off()
            if not self._wait_ms(random.randint(config.PAUSE_MIN_MS, config.PAUSE_MAX_MS)):
                return

        self.laser.on()
        pan_t, tilt_t = self._random_target()
        self._ease_to(pan_t, tilt_t)
        if not self.running:
            return
        self._wait_ms(random.randint(config.PAUSE_MIN_MS, config.PAUSE_MAX_MS))

    def run_forever(self):
        self.start()
        try:
            while self.running:
                self.tick()
        finally:
            self.laser.off()