"""PCA9685 16-channel 12-bit PWM driver (I2C) for hobby servos."""

import time

_MODE1 = 0x00
_MODE2 = 0x01
_PRESCALE = 0xFE
_LED0_ON_L = 0x06

_MODE1_RESTART = 0x80
_MODE1_SLEEP = 0x10
_MODE2_OUTDRV = 0x04


class PCA9685:
    """Single chip on the I2C bus; use one instance for all servo channels."""

    def __init__(self, i2c, address=0x40):
        self.i2c = i2c
        self.address = address
        self._freq_hz = 50
        self._period_us = 20_000
        self._write(_MODE2, _MODE2_OUTDRV)
        self._write(_MODE1, 0x00)
        self.set_pwm_freq(50)

    def _read(self, reg):
        return self.i2c.readfrom_mem(self.address, reg, 1)[0]

    def _write(self, reg, value):
        self.i2c.writeto_mem(self.address, reg, bytes((value & 0xFF,)))

    def set_pwm_freq(self, freq_hz):
        freq_hz = int(freq_hz)
        if freq_hz < 40:
            freq_hz = 40
        if freq_hz > 1000:
            freq_hz = 1000
        prescale = int(25_000_000.0 / (4096.0 * float(freq_hz)) + 0.5) - 1
        if prescale < 3:
            prescale = 3
        old = self._read(_MODE1)
        self._write(_MODE1, (old & 0x7F) | _MODE1_SLEEP)
        self._write(_PRESCALE, prescale)
        self._write(_MODE1, old)
        time.sleep_ms(5)
        self._write(_MODE1, old | _MODE1_RESTART)
        self._freq_hz = freq_hz
        self._period_us = int(1_000_000 / freq_hz)

    def set_pwm(self, channel, on, off):
        channel = int(channel)
        if channel < 0 or channel > 15:
            raise ValueError("channel")
        reg = _LED0_ON_L + 4 * channel
        buf = bytes((on & 0xFF, (on >> 8) & 0xFF, off & 0xFF, (off >> 8) & 0xFF))
        self.i2c.writeto_mem(self.address, reg, buf)

    def set_pulse_us(self, channel, pulse_us):
        pulse_us = max(0, min(int(pulse_us), self._period_us))
        ticks = int(pulse_us * 4096 / self._period_us)
        self.set_pwm(channel, 0, ticks)

    @property
    def freq_hz(self):
        return self._freq_hz

    @property
    def period_us(self):
        return self._period_us