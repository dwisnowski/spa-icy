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
                    server.poll()
                if toy.running:
                    toy.tick()
                else:
                    time.sleep_ms(50)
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