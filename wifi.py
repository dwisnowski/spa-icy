"""Wi-Fi join helper for Pico W / Pico 2 W."""

import network
import time

import config


def connect(timeout_s=20):
    if not config.WIFI_SSID:
        return None

    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    try:
        wlan.config(hostname=config.WIFI_HOSTNAME)
    except Exception:
        pass

    if not wlan.isconnected():
        wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
        start = time.ticks_ms()
        while not wlan.isconnected():
            if time.ticks_diff(time.ticks_ms(), start) > timeout_s * 1000:
                print("Wi-Fi connect timed out")
                return None
            time.sleep_ms(250)

    ip = wlan.ifconfig()[0]
    print("Wi-Fi OK:", ip)
    return ip
