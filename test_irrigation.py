import importlib.util
import tempfile
import unittest
from pathlib import Path

import config
import disease
from app import App
from controller import Controller, battery_percent, clean_settings, in_schedule, moisture_percent


class FakeCamera:
    def read(self):
        return "frame"

    def jpeg(self, frame, width=None):
        return b"small" if width else b"full"

    def release(self):
        pass


class FakeHw:
    def __init__(self):
        self.volts = [1.5]               # wet
        self.batt = 12.8
        self.relays = {"pump": False}
        self.led = None

    def soil_voltage(self, channel):
        return self.volts[channel]

    def power(self):
        return {"pv": None, "load": {"v": self.batt, "a": 1.0}}

    def set_relay(self, name, on):
        self.relays[name] = on

    def set_led(self, rgb):
        self.led = rgb

    def open_camera(self):
        return FakeCamera()

    def close(self):
        pass


class FakeDetector:
    def __init__(self, result=None):
        self.result = result or {"status": "disease", "label": "Early blight", "confidence": 0.87}

    def analyse_photo(self, jpg):
        if isinstance(self.result, Exception):
            raise self.result
        return dict(self.result), b"square"


class ControllerTest(unittest.TestCase):
    def setUp(self):
        self.hw = FakeHw()
        self.c = Controller(self.hw, dict(config.DEFAULT_SETTINGS))

    def tick(self, now, hhmm="12:00", day="2026-12-01"):
        return self.c.tick(now, day, hhmm)

    def test_wet_soil_is_not_watered(self):
        self.tick(0)
        self.assertFalse(self.hw.relays["pump"])

    def test_dry_soil_waters_then_soaks(self):
        self.hw.volts[0] = 2.7
        self.tick(0)
        self.assertTrue(self.hw.relays["pump"])
        self.tick(10)
        self.assertFalse(self.hw.relays["pump"])
        self.tick(60)
        self.assertFalse(self.hw.relays["pump"])     # still soaking
        self.tick(10 + 15 * 60)
        self.assertTrue(self.hw.relays["pump"])

    def test_broken_sensor_never_waters(self):
        for now, volts in enumerate((None, 0.0, 3.3)):
            self.hw.volts = [volts]
            status = self.tick(now)
            self.assertFalse(self.hw.relays["pump"])
            self.assertIsNone(status["zones"]["tomato"]["moisture"])

    def test_manual_run_cannot_be_extended(self):
        self.c.start("pump", 999, 0, "manual")
        self.c.start("pump", 999, 50, "manual")
        self.tick(59)
        self.assertTrue(self.hw.relays["pump"])
        self.tick(60)
        self.assertFalse(self.hw.relays["pump"])

    def test_daily_limit_blocks_and_resets_next_day(self):
        self.c.settings["daily_max_sec"] = 30
        self.tick(0)
        self.c.start("pump", 60, 0, "manual")
        self.tick(31)
        self.assertFalse(self.hw.relays["pump"])
        self.assertTrue(self.c.start("pump", 5, 32, "manual"))
        self.tick(33, day="2026-12-02")
        self.assertEqual(self.c.start("pump", 5, 33, "manual"), "")

    def test_low_battery_stops_pump_and_light(self):
        self.tick(0)
        self.assertNotEqual(self.hw.led, (0, 0, 0))
        self.c.start("pump", 60, 0, "manual")
        self.hw.batt = 11.0
        for t in range(1, 5):
            self.tick(t)
        self.assertTrue(self.hw.relays["pump"])      # a short dip is ignored
        self.tick(5)
        self.assertFalse(self.hw.relays["pump"])
        self.assertEqual(self.hw.led, (0, 0, 0))
        self.hw.batt = 12.0
        self.assertTrue(self.tick(6)["battery_low"])  # below the resume voltage
        self.hw.batt = 12.5
        self.assertFalse(self.tick(7)["battery_low"])

    def test_manual_tests_only_in_manual_mode(self):
        self.assertTrue(self.c.test_pump(0))
        self.assertTrue(self.c.test_led("red"))
        self.assertFalse(self.hw.relays["pump"])
        self.c.settings["auto"] = False
        self.hw.batt = 0.0                          # power section not connected
        for t in range(6):
            self.tick(t)
        self.assertTrue(self.c.batt_low)
        self.assertEqual(self.c.test_pump(10), "")
        self.assertEqual(self.c.test_led("green"), "")
        self.tick(11)
        self.assertTrue(self.hw.relays["pump"])     # the lock does not stop a test
        self.assertEqual(self.hw.led, (0, 255, 0))
        self.assertTrue(self.c.test_pump(11))       # cannot be extended
        self.tick(20)
        self.assertFalse(self.hw.relays["pump"])
        self.assertTrue(self.c.start("pump", 5, 21, "manual"))    # normal run still locked
        self.c.test_pump(22)
        self.c.settings["auto"] = True
        self.tick(23)
        self.assertFalse(self.hw.relays["pump"])    # Auto ends all tests
        self.assertEqual(self.hw.led, (0, 0, 0))

    def test_helpers(self):
        self.assertEqual(moisture_percent(2.8, 2.8, 1.3), 0)
        self.assertEqual(moisture_percent(1.3, 2.8, 1.3), 100)
        self.assertEqual(battery_percent(12.2), 50)
        self.assertTrue(in_schedule("23:00", "18:00", "06:00"))
        self.assertFalse(in_schedule("12:00", "18:00", "06:00"))

    def test_settings_validation(self):
        base = dict(config.DEFAULT_SETTINGS)
        self.assertEqual(clean_settings(base, {"water_sec": "999"})["water_sec"], 120)
        for bad in ({"nope": 1}, {"auto": "yes"}, {"led_on": "25:00"}, {"water_sec": "nan"}):
            with self.assertRaises(ValueError):
                clean_settings(base, bad)


class AppTest(unittest.TestCase):
    def test_settings_persist_and_photo_is_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            app = App(FakeHw(), folder, FakeDetector())
            self.assertEqual(app.command({"cmd": "settings", "values": {"panel_wp": 50}}), "")
            self.assertEqual(app.photo("tomato"), "")
            self.assertTrue(app.photo("../x"))
            app.step()
            app.db.close()
            again = App(FakeHw(), folder, FakeDetector())
            self.assertEqual(again.controller.settings["panel_wp"], 50)
            again.db.close()

    def test_camera_start_stop_and_idle_off(self):
        with tempfile.TemporaryDirectory() as folder:
            app = App(FakeHw(), folder, FakeDetector())
            self.assertEqual(app.command({"cmd": "camera", "on": True}), "")
            self.assertTrue(app.camera.on)
            self.assertEqual(app.camera.snapshot(), b"full")
            self.assertEqual(app.camera.latest(), b"small")
            self.assertEqual(app.photo("tomato"), "")
            self.assertTrue(app.camera.on)               # a photo leaves a running camera on
            app.command({"cmd": "camera", "on": False})
            self.assertFalse(app.camera.on)
            self.assertIsNone(app.camera.latest())
            app.camera.IDLE_SEC = 0.3
            app.camera.start()
            app.camera.thread.join(timeout=3)
            self.assertFalse(app.camera.on)              # nobody watching
            app.db.close()

    def test_photo_is_checked_and_logged(self):
        with tempfile.TemporaryDirectory() as folder:
            app = App(FakeHw(), folder, FakeDetector())
            self.assertIsNone(app.state()["analysis"])
            self.assertEqual(app.photo("tomato"), "")
            self.assertEqual(app.state()["analysis"]["label"], "Early blight")
            self.assertEqual((Path(folder) / "analysis.jpg").read_bytes(), b"square")
            self.assertEqual(app.state()["events"][0][1:], ("ai", "leaf check: Early blight (87%)"))
            app.db.close()
            again = App(FakeHw(), folder, FakeDetector(OSError("no model")))
            self.assertEqual(again.state()["analysis"]["confidence"], 0.87)    # survives a restart
            self.assertEqual(again.photo("tomato"), "")                      # the photo is still saved
            self.assertEqual(again.state()["analysis"]["status"], "unavailable")
            self.assertFalse((Path(folder) / "analysis.jpg").exists())        # no stale picture
            again.db.close()


HAS_CV2 = importlib.util.find_spec("cv2") is not None
HAS_MODEL = (disease.MODEL_DIR / "tomato_leaf.onnx").exists()


@unittest.skipUnless(HAS_CV2, "OpenCV not installed")
class DetectorTest(unittest.TestCase):
    def setUp(self):
        import numpy
        self.np = numpy
        self.detector = disease.Detector()
        self.detector.net = object()            # no model needed: the scores are given
        self.detector.info = {"min_confidence": 0.7, "min_leaf_fraction": 0.15, "guide_fraction": 0.8,
                              "classes": [{"id": "early_blight", "name": "Early blight"},
                                          {"id": "healthy", "name": "Healthy"}]}
        self.green = numpy.full((100, 160, 3), (40, 160, 40), numpy.uint8)

    def status(self, scores, image=None):
        self.detector.scores = lambda _: self.np.array(scores)
        return self.detector.analyse(self.green if image is None else image)["status"]

    def test_status(self):
        self.assertEqual(self.status([0.9, 0.1]), "disease")
        self.assertEqual(self.status([0.1, 0.9]), "healthy")
        self.assertEqual(self.status([0.6, 0.4]), "uncertain")
        grey = self.np.full((100, 100, 3), 128, self.np.uint8)
        self.assertEqual(self.status([0.9, 0.1], grey), "no_leaf")

    def test_only_the_guide_square_is_analysed(self):
        self.assertEqual(disease.center_square(self.green, 0.8).shape[:2], (80, 80))


@unittest.skipUnless(HAS_CV2 and HAS_MODEL, "OpenCV or model not installed")
class ModelTest(unittest.TestCase):
    def test_model_matches_its_labels(self):
        import cv2
        import numpy
        photo = numpy.full((720, 1280, 3), (40, 160, 40), numpy.uint8)
        detector = disease.Detector()
        result, square = detector.analyse_photo(cv2.imencode(".jpg", photo)[1].tobytes())
        self.assertIn(result["status"], ("healthy", "disease", "uncertain"))
        self.assertTrue(square)
        scores = detector.scores(photo)
        self.assertEqual(len(scores), len(detector.info["classes"]))
        self.assertAlmostEqual(float(scores.sum()), 1.0, places=4)
        # the dashboard draws the guide box with its own copy of this number
        page = (disease.MODEL_DIR.parent / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn(f"const GUIDE = {detector.info['guide_fraction']};", page)


if __name__ == "__main__":
    unittest.main()
