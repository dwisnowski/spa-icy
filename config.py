# spa-icy — pin map and motion limits for Raspberry Pi Pico 2 W

# PWM / GPIO pins (change if your wiring differs)
PAN_PIN = 0
TILT_PIN = 1
LASER_PIN = 2

# Hobby-servo timing (E-flite EFLRS75 / Hitec HS-55 class)
SERVO_FREQ_HZ = 50
SERVO_MIN_US = 500
SERVO_MAX_US = 2500
SERVO_CENTER_US = 1500

# Soft travel limits in degrees (0–180). Keep clear of mechanical stops.
PAN_MIN_DEG = 30
PAN_MAX_DEG = 150
TILT_MIN_DEG = 40
TILT_MAX_DEG = 140

# Motion feel
STEP_DEG = 2.0          # degrees per ease step
STEP_DELAY_MS = 20      # delay between ease steps
PAUSE_MIN_MS = 200
PAUSE_MAX_MS = 1200
LASER_OFF_CHANCE = 8    # 1-in-N chance to pause with laser off

# Wi-Fi — set credentials in `.env` on your computer, then `make deploy`.
# (Deploy writes gitignored `secrets.py` on the Pico.) Leave SSID empty to skip Wi-Fi.
WIFI_SSID = ""
WIFI_PASSWORD = ""
WIFI_HOSTNAME = "spa-icy"
HTTP_PORT = 80

# Start chasing as soon as the board boots (web UI can still stop/start)
AUTO_START = True

try:
    import secrets as _secrets
except ImportError:
    _secrets = None

if _secrets:
    if getattr(_secrets, "WIFI_SSID", None):
        WIFI_SSID = _secrets.WIFI_SSID
    if getattr(_secrets, "WIFI_PASSWORD", None):
        WIFI_PASSWORD = _secrets.WIFI_PASSWORD
    if getattr(_secrets, "WIFI_HOSTNAME", None):
        WIFI_HOSTNAME = _secrets.WIFI_HOSTNAME
