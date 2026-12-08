"""Pan-tilt laser chase patterns for spicy kitties."""

import random
import time

import config
from laser import Laser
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
        self.pan = create_servo(
            _pan_output(),
            min_deg=config.PAN_MIN_DEG,
            max_deg=config.PAN_MAX_DEG,
        )
        self.tilt = create_servo(
            _tilt_output(),
            min_deg=config.TILT_MIN_DEG,
            max_deg=config.TILT_MAX_DEG,
        )
        self.laser = Laser(config.LASER_PIN)
        self.running = False
        self._on_wait = None
        self.pan.center()
        self.tilt.center()

    def set_wait_hook(self, callback):
        """Optional callback polled during sleeps so Wi-Fi UI stays responsive."""
        self._on_wait = callback

    def _wait_ms(self, ms):
        end = time.ticks_add(time.ticks_ms(), ms)
        while time.ticks_diff(end, time.ticks_ms()) > 0:
            if self._on_wait:
                self._on_wait()
            if not self.running:
                return False
            time.sleep_ms(20)
        return self.running

    def stop(self):
        self.running = False
        self.laser.off()
        self.pan.center()
        self.tilt.center()

    def start(self):
        self.running = True

    def status(self):
        """Realtime pan/tilt PWM + laser GPIO snapshot for the web UI."""
        return {
            "running": self.running,
            "servo_backend": (config.SERVO_BACKEND or "gpio").lower(),
            "pan": self.pan.status(),
            "tilt": self.tilt.status(),
            "laser": self.laser.status(),
        }

    def _ease_to(self, pan_target, tilt_target):
        while self.running:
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
            if not self._wait_ms(config.STEP_DELAY_MS):
                return

    def _random_target(self):
        return (
            random.uniform(config.PAN_MIN_DEG, config.PAN_MAX_DEG),
            random.uniform(config.TILT_MIN_DEG, config.TILT_MAX_DEG),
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
