"""Hardware wiring and default settings."""

# GPIO (BCM numbering)
PIN_RELAY_PUMP = 17        # physical pin 11; the pump feeds the sprinkler
RELAY_ACTIVE_LOW = True    # most relay modules switch on with a LOW signal
# common-cathode RGB LED: red, green, blue (physical pins 29, 31, 33), cathode to GND
PINS_LED = (5, 6, 13)

# I2C bus 1 (SDA GPIO2, SCL GPIO3)
ADS1115_ADDR = 0x48
INA219_PV_ADDR = 0x40      # between solar panel and SCC
INA219_LOAD_ADDR = 0x41    # between SCC load output and the system (bridge A0)
INA219_SHUNT_OHM = 0.1     # standard module: +/-3.2 A, 26 V maximum

CAMERA_INDEX = 0
CAMERA_SIZE = (1280, 720)

ZONES = ("tomato",)        # one soil sensor, on ADS1115 channel A0

# Used by the dashboard; every key can be changed there.
DEFAULT_SETTINGS = {
    "auto": True,
    "tomato_enabled": True,
    "tomato_low": 45,          # water when moisture is below this %
    "tomato_dry_v": 2.80,      # sensor voltage in dry air
    "tomato_wet_v": 1.30,      # sensor voltage in water
    "water_sec": 10,           # length of one automatic watering
    "soak_min": 15,            # wait before the next automatic watering
    "max_run_sec": 60,         # hard limit for one run (manual too)
    "daily_max_sec": 300,      # all watering per day (dry-run protection)
    "led_on": "06:00",
    "led_off": "18:00",
    "led_enabled": True,
    "led_color": "#ff2060",
    "led_brightness": 100,     # %
    "panel_wp": 0,             # 0 = not entered yet
    "battery_ah": 7.0,
    "batt_low_v": 11.8,        # pump and grow light stop below this
    "batt_ok_v": 12.3,         # and resume at this
}

# (minimum, maximum) for numeric settings
LIMITS = {
    "tomato_low": (5, 95),
    "tomato_dry_v": (0.5, 3.3), "tomato_wet_v": (0.5, 3.3),
    "water_sec": (1, 120), "soak_min": (1, 240),
    "max_run_sec": (1, 300), "daily_max_sec": (10, 3600),
    "led_brightness": (0, 100),
    "panel_wp": (0, 1000), "battery_ah": (1, 500),
    "batt_low_v": (10.0, 13.0), "batt_ok_v": (10.5, 14.0),
}
