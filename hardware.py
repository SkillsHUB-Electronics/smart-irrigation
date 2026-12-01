"""Real Raspberry Pi 5 hardware, and a simulator with the same methods."""
import math
import random
import time

import config


class PiHardware:
    def __init__(self):
        # imported here so the simulator runs on a laptop without them
        from gpiozero import RGBLED, OutputDevice
        from smbus2 import SMBus

        active_high = not config.RELAY_ACTIVE_LOW
        self.relays = {
            "pump": OutputDevice(config.PIN_RELAY_PUMP, active_high=active_high, initial_value=False),
        }
        self.bus = SMBus(1)
        self.led = RGBLED(*config.PINS_LED)     # active high = common cathode

    def soil_voltage(self, channel):
        """ADS1115 single-shot read, +/-4.096 V range. None if it does not answer."""
        cfg = 0x8000 | ((4 + channel) << 12) | 0x0200 | 0x0100 | 0x0083
        try:
            self.bus.write_i2c_block_data(config.ADS1115_ADDR, 1, [cfg >> 8, cfg & 0xFF])
            time.sleep(0.01)
            hi, lo = self.bus.read_i2c_block_data(config.ADS1115_ADDR, 0, 2)
        except OSError:
            return None
        raw = int.from_bytes(bytes([hi, lo]), "big", signed=True)
        return raw * 4.096 / 32768

    def _ina219(self, addr):
        try:
            shunt = self.bus.read_i2c_block_data(addr, 1, 2)
            bus = self.bus.read_i2c_block_data(addr, 2, 2)
        except OSError:
            return None
        amps = int.from_bytes(bytes(shunt), "big", signed=True) * 10e-6 / config.INA219_SHUNT_OHM
        volts = (int.from_bytes(bytes(bus), "big") >> 3) * 0.004
        return {"v": volts, "a": amps}

    def power(self):
        return {"pv": self._ina219(config.INA219_PV_ADDR), "load": self._ina219(config.INA219_LOAD_ADDR)}

    def set_relay(self, name, on):
        self.relays[name].value = on

    def set_led(self, rgb):
        """rgb = three values 0-255."""
        self.led.color = tuple(value / 255 for value in rgb)

    def open_camera(self):
        """The USB camera as a UsbCamera, or None."""
        try:
            import cv2
        except ImportError:
            return None
        cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_SIZE[0])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_SIZE[1])
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not cap.isOpened() or not cap.read()[0]:
            cap.release()
            return None
        return UsbCamera(cv2, cap)

    def close(self):
        for relay in self.relays.values():
            relay.off()
        self.led.off()


class UsbCamera:
    def __init__(self, cv2, cap):
        self.cv2, self.cap = cv2, cap

    def read(self):
        ok, frame = self.cap.read()
        return frame if ok else None

    def jpeg(self, frame, width=None):
        if width and frame.shape[1] > width:
            height = round(frame.shape[0] * width / frame.shape[1])
            frame = self.cv2.resize(frame, (width, height))
        ok, data = self.cv2.imencode(".jpg", frame)
        return data.tobytes() if ok else None

    def release(self):
        self.cap.release()


class SimHardware:
    """Soil dries slowly and gets wet while the pump is on."""

    def __init__(self):
        self.moisture = [55.0]
        self.relays = {"pump": False}
        self.led = (0, 0, 0)
        self.last = time.monotonic()

    def soil_voltage(self, channel):
        if channel == 0:
            now = time.monotonic()
            step, self.last = now - self.last, now
            change = step * (1.5 if any(self.relays.values()) else -0.1)
            self.moisture = [min(100.0, max(0.0, m + change)) for m in self.moisture]
        return 2.80 - 1.50 * self.moisture[channel] / 100

    def power(self):
        sun = max(0.0, math.sin(time.time() / 120))
        load = 0.9 + (1.5 if self.relays["pump"] else 0) + (0.3 if any(self.led) else 0)
        return {
            "pv": {"v": 18.0 * min(1.0, sun * 3), "a": 1.6 * sun},
            "load": {"v": 12.6 + 0.4 * sun + random.uniform(-0.02, 0.02), "a": load},
        }

    def set_relay(self, name, on):
        self.relays[name] = on

    def set_led(self, rgb):
        self.led = rgb

    def open_camera(self):
        return None

    def close(self):
        self.relays = {"pump": False}
