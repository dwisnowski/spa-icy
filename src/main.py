"""spa-icy — pan/tilt laser cat toy for Raspberry Pi Pico 2 W."""

import sys
import time

import config
import network
import wifi
from toy import CatToy
from web import WebServer


def _start_server(toy):
    wlan = network.WLAN(network.STA_IF)
    if not wlan.isconnected():
        return None
    ip = wlan.ifconfig()[0]
    if not ip or ip == "0.0.0.0":
        return None
    try:
        server = WebServer(toy)
        server.start()
    except Exception as exc:
        sys.print_exception(exc)
        return None
    toy.set_wait_hook(server.poll)
    print("Open http://%s/" % ip)
    return server


def main():
    toy = CatToy()
    print("spa-icy ready")
    backend = (config.SERVO_BACKEND or "gpio").lower()
    if backend == "pca9685":
        laser_out = (
            "PWM%d" % config.LASER_CHANNEL
            if (getattr(config, "LASER_BACKEND", "gpio") or "gpio").lower() == "pca9685"
            else "GP%d" % config.LASER_PIN
        )
        print(
            "servos: PCA9685 @ 0x%02X I2C GP%d/GP%d  pan PWM%d  tilt PWM%d  laser %s"
            % (
                config.PCA9685_I2C_ADDR,
                config.PCA9685_SDA_PIN,
                config.PCA9685_SCL_PIN,
                config.PAN_CHANNEL,
                config.TILT_CHANNEL,
                laser_out,
            )
        )
    else:
        print(
            "pan GP%d  tilt GP%d  laser GP%d"
            % (config.PAN_PIN, config.TILT_PIN, config.LASER_PIN)
        )

    server = None
    if config.WIFI_SSID:
        ip = wifi.connect()
        if ip:
            server = _start_server(toy)
        else:
            print("No Wi-Fi yet — set .env and run make deploy.")
    else:
        print("No Wi-Fi — set WIFI_SSID in .env and run make deploy.")

    if config.AUTO_START:
        toy.start()
        toy.laser.on()

    try:
        while True:
            try:
                if server is None and config.WIFI_SSID:
                    ip = wifi.connect()
                    if ip:
                        server = _start_server(toy)

                if server:
                    for _ in range(3):
                        server.poll()
                if toy.running:
                    toy.tick()
                else:
                    time.sleep_ms(20)
            except Exception as exc:
                sys.print_exception(exc)
                time.sleep_ms(200)
    except KeyboardInterrupt:
        pass
    finally:
        toy.stop()
        toy.pan.deinit()
        toy.tilt.deinit()
        print("stopped")


# MicroPython executes main.py directly at boot (__name__ is "__main__").
main()