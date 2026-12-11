# spa-icy — pin map and motion limits for Raspberry Pi Pico 2 W

# Servo output backend: "gpio" (Pico PWM) or "pca9685" (I2C driver board).
SERVO_BACKEND = "pca9685"

# --- GPIO backend (SERVO_BACKEND = "gpio") ---
PAN_PIN = 0
TILT_PIN = 1

# --- PCA9685 backend (SERVO_BACKEND = "pca9685") ---
# I2C0 on GP4/GP5 is the usual choice (leaves GP0–GP2 free for laser / extras).
PCA9685_I2C_ID = 0
PCA9685_SDA_PIN = 4
PCA9685_SCL_PIN = 5
PCA9685_I2C_FREQ = 400_000
PCA9685_I2C_ADDR = 0x40
PAN_CHANNEL = 1
TILT_CHANNEL = 2

# Laser: "gpio" (Pico GP + transistor) or "pca9685" (driver PWM channel).
LASER_BACKEND = "pca9685"
LASER_CHANNEL = 0
LASER_PIN = 2
# PCA9685 on-state pulse width (µs). 0 = full period. Only used when LASER_SWITCH_MODE = "pwm".
LASER_ON_US = 0
# "digital" = PWM0 only full on or release (no dimming). Use with laser + on channel V+
# and an N-MOSFET on laser − driven by PWM0 SIG (see docs/wiring.md).
LASER_SWITCH_MODE = "digital"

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
STEP_DEG = 2.0
STEP_DELAY_MS = 20
PAUSE_MIN_MS = 200
PAUSE_MAX_MS = 1200
LASER_OFF_CHANCE = 8

# Wi-Fi — set credentials in `.env` on your computer, then `make deploy`.
WIFI_SSID = ""
WIFI_PASSWORD = ""
WIFI_HOSTNAME = "spa-icy"
HTTP_PORT = 80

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