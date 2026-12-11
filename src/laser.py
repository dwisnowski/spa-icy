"""Laser output: Pico GPIO or PCA9685 PWM channel."""

from machine import Pin

import config


class GpioLaser:
    def __init__(self, pin=config.LASER_PIN, active_high=True):
        self.driver = "gpio"
        self.pin = int(pin)
        self.channel = None
        self._active_high = active_high
        self._pin = Pin(pin, Pin.OUT)
        self._enabled = False
        self._powered = False
        self.off()

    @property
    def enabled(self):
        return self._enabled

    def gpio_level(self):
        if self._active_high:
            return 1 if self._enabled else 0
        return 0 if self._enabled else 1

    def set(self, enabled):
        self._enabled = bool(enabled)
        self._powered = self._enabled
        self._pin.value(self.gpio_level())
        return self._enabled

    def toggle(self):
        return self.set(not self._enabled)

    def on(self):
        return self.set(True)

    def off(self):
        return self.set(False)

    def release(self):
        self.off()

    def set_pulse_us(self, pulse_us):
        return self.set(int(pulse_us) > 0)

    def status(self):
        return {
            "driver": self.driver,
            "pin": self.pin,
            "channel": None,
            "label": "GP%d" % self.pin,
            "on": self._enabled,
            "powered": self._powered,
            "gpio": self.gpio_level(),
            "pulse_us": int(self._enabled),
            "period_us": 1,
            "duty": 1.0 if self._enabled else 0.0,
            "min_pulse_us": 0,
            "max_pulse_us": 1,
            "switch_mode": "digital",
            "active_high": self._active_high,
        }


class Pca9685Laser:
    def __init__(self, channel=None, active_high=True):
        from servo import _get_pca9685

        self.driver = "pca9685"
        self.channel = int(channel if channel is not None else config.LASER_CHANNEL)
        self.pin = self.channel
        self._active_high = active_high
        self._board = _get_pca9685()
        self._enabled = False
        self._powered = False
        self._pulse_us = 0
        self.off()

    @property
    def enabled(self):
        return self._enabled

    def _switch_mode(self):
        return (getattr(config, "LASER_SWITCH_MODE", "pwm") or "pwm").lower()

    def _digital_switch(self):
        return self._switch_mode() == "digital"

    def _full_on_pulse_us(self):
        return int(self._board.period_us)

    def _on_pulse_us(self):
        if self._digital_switch():
            return self._full_on_pulse_us()
        us = int(getattr(config, "LASER_ON_US", 2500))
        period = int(self._board.period_us)
        if us <= 0 or us >= period:
            return period
        return us

    def gpio_level(self):
        """Logical high when laser is on and the PWM output is active."""
        if not self._enabled or not self._powered:
            return 0
        return 1 if self._active_high else 0

    def _apply_pulse(self, pulse_us):
        period = int(self._board.period_us)
        if self._digital_switch():
            if int(pulse_us) <= 0 or not self._active_high:
                self.release()
                self._enabled = False
                return 0
            pulse_us = period
        else:
            pulse_us = max(0, min(int(pulse_us), period))
            if pulse_us <= 0 or not self._active_high:
                self.release()
                self._enabled = False
                return 0
        self._board.set_pulse_us(self.channel, pulse_us)
        self._pulse_us = pulse_us
        self._powered = True
        self._enabled = True
        return pulse_us

    def set_pulse_us(self, pulse_us):
        return self._apply_pulse(pulse_us)

    def on(self):
        return self._apply_pulse(self._on_pulse_us())

    def off(self):
        self._enabled = False
        self.release()
        return self._enabled

    def release(self):
        self._board.release_channel(self.channel)
        self._powered = False
        self._pulse_us = 0

    def set(self, enabled):
        if enabled:
            return self.on()
        return self.off()

    def toggle(self):
        return self.set(not self._enabled)

    def status(self):
        period_us = float(self._board.period_us)
        duty = self._pulse_us / period_us if (period_us and self._powered) else 0.0
        return {
            "driver": self.driver,
            "pin": self.channel,
            "channel": self.channel,
            "label": "PWM%d" % self.channel,
            "i2c_addr": self._board.address,
            "on": self._enabled,
            "powered": self._powered,
            "gpio": self.gpio_level(),
            "pulse_us": int(self._pulse_us) if self._powered else 0,
            "freq_hz": self._board.freq_hz,
            "period_us": int(period_us),
            "duty": round(duty, 4),
            "min_pulse_us": 0,
            "max_pulse_us": int(period_us),
            "switch_mode": self._switch_mode(),
            "active_high": self._active_high,
        }


def create_laser(**kwargs):
    backend = (getattr(config, "LASER_BACKEND", None) or "gpio").lower()
    if backend == "pca9685":
        return Pca9685Laser(**kwargs)
    return GpioLaser(**kwargs)


# Back-compat
Laser = create_laser