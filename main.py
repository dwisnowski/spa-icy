"""spa-icy — pan/tilt laser cat toy for Raspberry Pi Pico 2 W."""

import time

import config
import wifi
from toy import CatToy
from web import WebServer


def main():
    toy = CatToy()
    print("spa-icy ready")
    print(
        "pan GP%d  tilt GP%d  laser GP%d"
        % (config.PAN_PIN, config.TILT_PIN, config.LASER_PIN)
    )

    server = None
    ip = wifi.connect()
    if ip:
        server = WebServer(toy)
        server.start()
        toy.set_wait_hook(server.poll)
        print("Open http://%s/" % ip)
    else:
        print("No Wi-Fi — set WIFI_SSID in config.py for the phone UI.")

    if config.AUTO_START:
        toy.start()
        toy.laser.on()

    try:
        while True:
            if server:
                server.poll()
            if toy.running:
                toy.tick()
            else:
                time.sleep_ms(50)
    except KeyboardInterrupt:
        pass
    finally:
        toy.stop()
        toy.pan.deinit()
        toy.tilt.deinit()
        print("stopped")


if __name__ == "__main__":
    main()
