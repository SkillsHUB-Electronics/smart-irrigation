"""All decisions: watering, grow light, battery protection."""
import re

import config

OUTPUTS = ("pump",)
TEST_PUMP_SEC = 10           # short: there is no tank level sensor
TEST_COLOURS = {"red": (255, 0, 0), "green": (0, 255, 0), "blue": (0, 0, 255),
                "white": (255, 255, 255), "off": (0, 0, 0)}


def clean_settings(current, changes):
    """Return current settings with the valid changes applied. Raises ValueError."""
    new = dict(current)
    for key, value in changes.items():
        if key not in config.DEFAULT_SETTINGS:
            raise ValueError(f"unknown setting: {key}")
        default = config.DEFAULT_SETTINGS[key]
        if isinstance(default, bool):
            if not isinstance(value, bool):
                raise ValueError(f"{key} must be true or false")
        elif key in config.LIMITS:
            value = float(value)
            if value != value:      # NaN
                raise ValueError(f"{key} must be a number")
            low, high = config.LIMITS[key]
            value = min(high, max(low, value))
            if isinstance(default, int):
                value = int(round(value))
        elif key in ("led_on", "led_off"):
            if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(value)):
                raise ValueError(f"{key} must be HH:MM")
        elif key == "led_color":
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)):
                raise ValueError("led_color must be #rrggbb")
        new[key] = value
    return new


def moisture_percent(volts, dry_v, wet_v):
    """Capacitive sensor: voltage falls as the soil gets wetter. None = bad reading."""
    if volts is None or not 0.3 < volts < 3.25 or dry_v - wet_v < 0.2:
        return None
    return round(min(100.0, max(0.0, (dry_v - volts) / (dry_v - wet_v) * 100)), 1)


def battery_percent(volts):
    """Rough resting-voltage estimate for a 12 V lead-acid battery."""
    table = [(11.6, 0), (11.9, 25), (12.2, 50), (12.4, 75), (12.7, 100)]
    if volts <= table[0][0]:
        return 0
    for (v0, p0), (v1, p1) in zip(table, table[1:]):
        if volts <= v1:
            return round(p0 + (volts - v0) / (v1 - v0) * (p1 - p0))
    return 100


def in_schedule(hhmm, start, end):
    if start <= end:
        return start <= hhmm < end
    return hhmm >= start or hhmm < end       # crosses midnight


class Controller:
    LOW_READINGS = 5      # consecutive readings before the low-battery lockout

    def __init__(self, hw, settings, log=lambda kind, text: None):
        self.hw = hw
        self.settings = settings
        self.log = log
        self.until = {name: 0.0 for name in OUTPUTS}   # run end time, 0 = off
        self.started = {name: 0.0 for name in OUTPUTS}
        self.next_auto = 0.0
        self.low_count = 0
        self.batt_low = False
        self.day = None
        self.used_sec = 0.0
        self.last_now = None
        self.led_state = None
        self.led_test = None      # colour name chosen on the Test tab
        self.testing = False      # the pump is running as a test
        self.status = {}

    # --- watering -----------------------------------------------------------
    def blocked(self):
        if self.batt_low:
            return "battery low"
        if self.used_sec >= self.settings["daily_max_sec"]:
            return "daily watering limit reached"
        return ""

    def start(self, name, seconds, now, source):
        reason = self.blocked()
        if reason:
            return reason
        seconds = min(seconds, self.settings["max_run_sec"])
        if not self.until[name]:
            self.started[name] = now
        # a repeated request never extends a run past max_run_sec
        self.until[name] = min(now + seconds, self.started[name] + self.settings["max_run_sec"])
        self.hw.set_relay(name, True)
        self.log("water", f"{name} on for {seconds:.0f} s ({source})")
        return ""

    def stop(self, name):
        if self.until[name]:
            self.log("water", f"{name} off")
        self.until[name] = 0.0
        self.testing = False
        self.hw.set_relay(name, False)

    # --- manual tests -------------------------------------------------------
    # Tests work only in Manual mode and ignore the battery and daily lockouts,
    # so that wiring can be checked before the power section is connected.
    def test_pump(self, now):
        if self.settings["auto"]:
            return "switch to Manual mode first"
        if self.until["pump"]:
            return "pump is already running"
        self.testing = True
        self.started["pump"], self.until["pump"] = now, now + TEST_PUMP_SEC
        self.hw.set_relay("pump", True)
        self.log("test", f"pump test {TEST_PUMP_SEC} s")
        return ""

    def test_led(self, colour):
        """A name from TEST_COLOURS, or "schedule" to end the LED test."""
        if self.settings["auto"]:
            return "switch to Manual mode first"
        if colour != "schedule" and colour not in TEST_COLOURS:
            return "unknown colour"
        self.led_test = None if colour == "schedule" else colour
        if self.led_test:
            self.apply_led(TEST_COLOURS[self.led_test])
        return ""

    # --- one control step ---------------------------------------------------
    def tick(self, now, today, hhmm):
        """now = monotonic seconds, today = 'YYYY-MM-DD', hhmm = 'HH:MM'."""
        s = self.settings
        if today != self.day:
            self.day, self.used_sec = today, 0.0
        if self.last_now is not None and any(self.until.values()):
            self.used_sec += now - self.last_now
        self.last_now = now

        power = self.hw.power()
        load = power["load"]
        if load:
            if load["v"] < s["batt_low_v"]:
                self.low_count += 1
                if self.low_count >= self.LOW_READINGS and not self.batt_low:
                    self.batt_low = True
                    self.log("power", f"battery low ({load['v']:.2f} V)")
            else:
                self.low_count = 0
                if self.batt_low and load["v"] >= s["batt_ok_v"]:
                    self.batt_low = False
                    self.log("power", "battery recovered")

        if s["auto"]:                         # back in Auto mode: tests end
            self.led_test = None
            if self.testing:
                self.stop("pump")
        for name in OUTPUTS:
            if self.until[name] and (now >= self.until[name] or (self.blocked() and not self.testing)):
                self.stop(name)

        zones = {}
        for channel, zone in enumerate(config.ZONES):
            volts = self.hw.soil_voltage(channel)
            percent = moisture_percent(volts, s[f"{zone}_dry_v"], s[f"{zone}_wet_v"])
            enabled = s[f"{zone}_enabled"]
            zones[zone] = {
                "volts": None if volts is None else round(volts, 3),
                "moisture": percent,
                "enabled": enabled,
                "dry": bool(enabled and percent is not None and percent < s[f"{zone}_low"]),
            }

        dry = [zone for zone, data in zones.items() if data["dry"]]
        if s["auto"] and dry and now >= self.next_auto and not any(self.until.values()) and not self.blocked():
            self.start("pump", s["water_sec"], now, "auto: " + ", ".join(dry) + " dry")
            self.next_auto = now + s["water_sec"] + s["soak_min"] * 60

        if self.led_test:
            led_on = self.led_test != "off"
            self.apply_led(TEST_COLOURS[self.led_test])
        else:
            led_on = (s["led_enabled"] and not self.batt_low
                      and in_schedule(hhmm, s["led_on"], s["led_off"]))
            self.apply_led(self.led_rgb() if led_on else (0, 0, 0))

        self.status = {
            "zones": zones,
            "power": power,
            "battery_pct": battery_percent(load["v"]) if load else None,
            "battery_low": self.batt_low,
            "relays": {n: bool(self.until[n]) for n in OUTPUTS},
            "left": {n: max(0, round(self.until[n] - now)) if self.until[n] else 0 for n in OUTPUTS},
            "led": led_on,
            "led_test": self.led_test,
            "used_sec": round(self.used_sec),
            "next_auto_sec": max(0, round(self.next_auto - now)),
            "blocked": self.blocked(),
        }
        return self.status

    # --- grow light ---------------------------------------------------------
    def led_rgb(self):
        s = self.settings
        color = s["led_color"]
        return tuple(round(int(color[i:i + 2], 16) * s["led_brightness"] / 100) for i in (1, 3, 5))

    def apply_led(self, rgb):
        if rgb != self.led_state:
            self.hw.set_led(rgb)
            self.led_state = rgb

    def close(self):
        for name in OUTPUTS:
            self.stop(name)
        self.hw.close()
