"""Servo drivers: direct Pico PWM or PCA9685 I2C board."""

from machine import I2C, PWM, Pin

import config

try:
    from pca9685 import PCA9685
except ImportError:
    PCA9685 = None

_pca_board = None


def _backend():
    return (getattr(config, "SERVO_BACKEND", "gpio") or "gpio").lower()


def _get_pca9685():
    global _pca_board
    if _pca_board is None:
        if PCA9685 is None:
            raise RuntimeError("pca9685.py missing on device")
        sda = int(config.PCA9685_SDA_PIN)
        scl = int(config.PCA9685_SCL_PIN)
        i2c_id = int(config.PCA9685_I2C_ID)
        freq = int(getattr(config, "PCA9685_I2C_FREQ", 400_000))
        i2c = I2C(i2c_id, sda=Pin(sda), scl=Pin(scl), freq=freq)
        addr = int(config.PCA9685_I2C_ADDR)
        _pca_board = PCA9685(i2c, addr)
        _pca_board.set_pwm_freq(config.SERVO_FREQ_HZ)
    return _pca_board


class GpioServo:
    def __init__(
        self,
        pin,
        min_us=config.SERVO_MIN_US,
        max_us=config.SERVO_MAX_US,
        min_deg=0,
        max_deg=180,
        freq=config.SERVO_FREQ_HZ,
    ):
        self.driver = "gpio"
        self.pin = int(pin)
        self.channel = None
        self._min_us = min_us
        self._max_us = max_us
        self._min_deg = min_deg
        self._max_deg = max_deg
        self._freq = freq
        self._deg = (min_deg + max_deg) / 2
        self._pulse_us = float(config.SERVO_CENTER_US)
        self._powered = False
        self._pwm = None
        self.attach()
        self.write(self._deg)

    def read(self):
        return self._deg

    def pulse_us(self):
        return self._pulse_us

    def _deg_to_us(self, value):
        span = self._max_deg - self._min_deg
        return self._min_us + (value - self._min_deg) * (self._max_us - self._min_us) / span

    def _us_to_deg(self, pulse_us):
        span = self._max_us - self._min_us
        if not span:
            return self._deg
        return self._min_deg + (float(pulse_us) - self._min_us) * (self._max_deg - self._min_deg) / span

    def attach(self):
        if self._pwm is not None:
            self._powered = True
            return
        self._pwm = PWM(Pin(self.pin))
        self._pwm.freq(self._freq)
        self._powered = True

    def release(self):
        if self._pwm is not None:
            self._pwm.deinit()
            self._pwm = None
        self._powered = False
        self._pulse_us = 0.0

    def set_pulse_us(self, pulse_us):
        self.attach()
        pulse_us = max(self._min_us, min(self._max_us, int(pulse_us)))
        self._pulse_us = float(pulse_us)
        self._deg = self._us_to_deg(self._pulse_us)
        self._pwm.duty_ns(int(pulse_us * 1000))
        return self._pulse_us

    def write(self, value):
        self.attach()
        value = max(self._min_deg, min(self._max_deg, float(value)))
        self._deg = value
        us = self._deg_to_us(value)
        self._pulse_us = us
        self._pwm.duty_ns(int(us * 1000))
        return self._deg

    def center(self):
        mid = (self._min_deg + self._max_deg) / 2
        return self.write(mid)

    def set_limits(self, min_deg, max_deg):
        self._min_deg = float(min_deg)
        self._max_deg = float(max_deg)
        self.write(self._deg)

    def status(self):
        period_us = 1_000_000.0 / self._freq
        duty = self._pulse_us / period_us if (period_us and self._powered) else 0.0
        return {
            "driver": self.driver,
            "pin": self.pin,
            "channel": None,
            "label": "GP%d" % self.pin,
            "deg": round(self._deg, 2),
            "pulse_us": int(round(self._pulse_us)) if self._powered else 0,
            "freq_hz": self._freq,
            "period_us": int(period_us),
            "duty": round(duty, 4),
            "powered": self._powered,
            "min_pulse_us": int(self._min_us),
            "max_pulse_us": int(self._max_us),
            "min_deg": self._min_deg,
            "max_deg": self._max_deg,
        }

    def deinit(self):
        self.release()


class Pca9685Servo:
    def __init__(
        self,
        channel,
        min_us=config.SERVO_MIN_US,
        max_us=config.SERVO_MAX_US,
        min_deg=0,
        max_deg=180,
        freq=config.SERVO_FREQ_HZ,
    ):
        self.driver = "pca9685"
        self.channel = int(channel)
        self.pin = self.channel
        self._board = _get_pca9685()
        self._min_us = min_us
        self._max_us = max_us
        self._min_deg = min_deg
        self._max_deg = max_deg
        self._freq = freq
        self._deg = (min_deg + max_deg) / 2
        self._pulse_us = float(config.SERVO_CENTER_US)
        self._powered = False
        self.attach()
        self.write(self._deg)

    def read(self):
        return self._deg

    def pulse_us(self):
        return self._pulse_us

    def attach(self):
        self._powered = True

    def release(self):
        self._board.release_channel(self.channel)
        self._powered = False
        self._pulse_us = 0.0

    def _deg_to_us(self, value):
        span = self._max_deg - self._min_deg
        return self._min_us + (value - self._min_deg) * (self._max_us - self._min_us) / span

    def _us_to_deg(self, pulse_us):
        span = self._max_us - self._min_us
        if not span:
            return self._deg
        return self._min_deg + (float(pulse_us) - self._min_us) * (self._max_deg - self._min_deg) / span

    def set_pulse_us(self, pulse_us):
        if not self._powered:
            self.attach()
        pulse_us = max(self._min_us, min(self._max_us, int(pulse_us)))
        self._pulse_us = float(pulse_us)
        self._deg = self._us_to_deg(self._pulse_us)
        self._board.set_pulse_us(self.channel, pulse_us)
        return self._pulse_us

    def write(self, value):
        if not self._powered:
            self.attach()
        value = max(self._min_deg, min(self._max_deg, float(value)))
        self._deg = value
        us = self._deg_to_us(value)
        self._pulse_us = us
        self._board.set_pulse_us(self.channel, us)
        return self._deg

    def center(self):
        mid = (self._min_deg + self._max_deg) / 2
        return self.write(mid)

    def set_limits(self, min_deg, max_deg):
        self._min_deg = float(min_deg)
        self._max_deg = float(max_deg)
        self.write(self._deg)

    def status(self):
        period_us = float(self._board.period_us)
        duty = self._pulse_us / period_us if (period_us and self._powered) else 0.0
        return {
            "driver": self.driver,
            "pin": self.channel,
            "channel": self.channel,
            "label": "PWM%d" % self.channel,
            "i2c_addr": self._board.address,
            "deg": round(self._deg, 2),
            "pulse_us": int(round(self._pulse_us)) if self._powered else 0,
            "freq_hz": self._board.freq_hz,
            "period_us": int(self._board.period_us),
            "duty": round(duty, 4),
            "powered": self._powered,
            "min_pulse_us": int(self._min_us),
            "max_pulse_us": int(self._max_us),
            "min_deg": self._min_deg,
            "max_deg": self._max_deg,
        }

    def deinit(self):
        self.release()


def create_servo(output, **kwargs):
    """Build a servo on GPIO pin or PCA9685 channel per config.SERVO_BACKEND."""
    if _backend() == "pca9685":
        return Pca9685Servo(output, **kwargs)
    return GpioServo(output, **kwargs)


# Back-compat alias
Servo = create_servo