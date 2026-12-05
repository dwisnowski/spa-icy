"""Minimal PWM servo helper for MicroPython on Pico / Pico 2 W."""

from machine import PWM, Pin

import config


class Servo:
    def __init__(
        self,
        pin,
        min_us=config.SERVO_MIN_US,
        max_us=config.SERVO_MAX_US,
        min_deg=0,
        max_deg=180,
        freq=config.SERVO_FREQ_HZ,
    ):
        self.pin = int(pin)
        self._min_us = min_us
        self._max_us = max_us
        self._min_deg = min_deg
        self._max_deg = max_deg
        self._freq = freq
        self._deg = (min_deg + max_deg) / 2
        self._pulse_us = float(config.SERVO_CENTER_US)
        self._pwm = PWM(Pin(pin))
        self._pwm.freq(freq)
        self.write(self._deg)

    def read(self):
        return self._deg

    def pulse_us(self):
        return self._pulse_us

    def _deg_to_us(self, value):
        span = self._max_deg - self._min_deg
        return self._min_us + (value - self._min_deg) * (self._max_us - self._min_us) / span

    def write(self, value):
        value = max(self._min_deg, min(self._max_deg, float(value)))
        self._deg = value
        us = self._deg_to_us(value)
        self._pulse_us = us
        # Pico PWM duty_ns expects nanoseconds of high time each period.
        self._pwm.duty_ns(int(us * 1000))
        return self._deg

    def center(self):
        mid = (self._min_deg + self._max_deg) / 2
        return self.write(mid)

    def status(self):
        period_us = 1_000_000.0 / self._freq
        duty = self._pulse_us / period_us if period_us else 0.0
        return {
            "pin": self.pin,
            "deg": round(self._deg, 2),
            "pulse_us": int(round(self._pulse_us)),
            "freq_hz": self._freq,
            "duty": round(duty, 4),
            "min_deg": self._min_deg,
            "max_deg": self._max_deg,
        }

    def deinit(self):
        self._pwm.deinit()
