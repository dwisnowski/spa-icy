"""Laser / LED output. Drive a transistor/MOSFET from this GPIO when possible."""

from machine import Pin

import config


class Laser:
    def __init__(self, pin=config.LASER_PIN, active_high=True):
        self.pin = int(pin)
        self._active_high = active_high
        self._pin = Pin(pin, Pin.OUT)
        self._enabled = False
        self.off()

    @property
    def enabled(self):
        return self._enabled

    def gpio_level(self):
        """Actual driven GPIO level (0/1), matching realtime output."""
        if self._active_high:
            return 1 if self._enabled else 0
        return 0 if self._enabled else 1

    def set(self, enabled):
        self._enabled = bool(enabled)
        self._pin.value(self.gpio_level())
        return self._enabled

    def toggle(self):
        return self.set(not self._enabled)

    def on(self):
        return self.set(True)

    def off(self):
        return self.set(False)

    def status(self):
        return {
            "pin": self.pin,
            "on": self._enabled,
            "gpio": self.gpio_level(),
            "active_high": self._active_high,
        }
