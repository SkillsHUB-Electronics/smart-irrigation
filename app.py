"""Smart Irrigation: control loop + web dashboard.

    python app.py --sim     laptop, simulated hardware
    python app.py           Raspberry Pi
    add --lan to open the dashboard to other devices (there is no password)
"""
import argparse
import json
import signal
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import config
from camera import Camera
from controller import OUTPUTS, Controller, clean_settings
from disease import Detector

ROOT = Path(__file__).resolve().parent


class App:
    def __init__(self, hw, data_dir, detector=None):
        self.data = Path(data_dir)
        self.data.mkdir(parents=True, exist_ok=True)
        self.settings_file = self.data / "settings.json"
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.data / "log.db", check_same_thread=False)
        self.db.executescript(
            "CREATE TABLE IF NOT EXISTS events(ts TEXT, kind TEXT, text TEXT);"
            "CREATE TABLE IF NOT EXISTS samples(ts TEXT, tomato REAL,"
            " pv_w REAL, load_w REAL, batt_v REAL);")
        settings = dict(config.DEFAULT_SETTINGS)
        if self.settings_file.exists():
            try:
                saved = json.loads(self.settings_file.read_text(encoding="utf-8"))
                saved = {k: v for k, v in saved.items() if k in config.DEFAULT_SETTINGS}
                settings = clean_settings(settings, saved)
            except (ValueError, TypeError, AttributeError) as err:
                print(f"settings.json ignored: {err}", file=sys.stderr)
        self.controller = Controller(hw, settings, self.log)
        self.camera = Camera(hw)
        self.photo_lock = threading.Lock()
        self.detector = detector or Detector()
        try:
            self.analysis = json.loads((self.data / "analysis.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.analysis = None              # no photo has been checked yet
        self.last_sample = 0.0

    def log(self, kind, text):
        with self.lock:
            self.db.execute("INSERT INTO events VALUES(datetime('now','localtime'),?,?)", (kind, text))
            self.db.commit()

    def step(self):
        with self.lock:
            now = time.monotonic()
            status = self.controller.tick(now, time.strftime("%Y-%m-%d"), time.strftime("%H:%M"))
            if now - self.last_sample >= 60:
                self.last_sample = now
                pv, load = status["power"]["pv"], status["power"]["load"]
                self.db.execute(
                    "INSERT INTO samples VALUES(datetime('now','localtime'),?,?,?,?)",
                    (status["zones"]["tomato"]["moisture"],
                     pv and pv["v"] * pv["a"], load and load["v"] * load["a"], load and load["v"]))
                self.db.commit()

    def state(self):
        with self.lock:
            events = self.db.execute(
                "SELECT ts, kind, text FROM events ORDER BY rowid DESC LIMIT 20").fetchall()
            return {**self.controller.status, "settings": self.controller.settings, "events": events,
                    "camera_on": self.camera.on, "analysis": self.analysis}

    def command(self, body):
        """Handle one POST. Returns an error text, or "" on success."""
        if body.get("cmd") == "camera":       # outside the lock: opening takes a moment
            if body.get("on") is True:
                return self.camera.start()
            self.camera.stop()
            return ""
        with self.lock:
            c = self.controller
            cmd = body.get("cmd")
            if cmd == "settings":
                try:
                    new = clean_settings(c.settings, dict(body.get("values") or {}))
                except (ValueError, TypeError) as err:
                    return str(err)
                c.settings = new
                tmp = self.settings_file.with_suffix(".tmp")
                tmp.write_text(json.dumps(new, indent=2), encoding="utf-8")
                tmp.replace(self.settings_file)
                return ""
            if cmd == "relay":
                name = body.get("name")
                if name not in OUTPUTS:
                    return "unknown output"
                if body.get("on") is True:
                    return c.start(name, c.settings["max_run_sec"], time.monotonic(), "manual")
                c.stop(name)
                # a manual stop also holds off the automatic mode for one soak period
                c.next_auto = time.monotonic() + c.settings["soak_min"] * 60
                return ""
            if cmd == "test":
                if body.get("device") == "pump":
                    return c.test_pump(time.monotonic())
                if body.get("device") == "led":
                    return c.test_led(str(body.get("colour")))
                return "unknown device"
            return "unknown command"

    def photo(self, plant):
        """Light the LED white, take a picture, save it in data/photos/<plant>/."""
        if plant not in config.ZONES:
            return "unknown plant"
        with self.photo_lock:
            c = self.controller
            was_on = self.camera.on
            error = self.camera.start()
            if error:
                return error
            with self.lock:
                c.hw.set_led((255, 255, 255))
            try:
                time.sleep(1.0)               # light and exposure settle
                jpg = self.camera.snapshot()  # outside the lock: watering keeps running
            finally:
                with self.lock:
                    c.led_state = None        # next tick restores the grow light
                if not was_on:
                    self.camera.stop()
            if not jpg:
                return "camera not available"
            folder = self.data / "photos" / plant
            folder.mkdir(parents=True, exist_ok=True)
            (folder / time.strftime("%Y%m%d_%H%M%S.jpg")).write_bytes(jpg)
            (self.data / "latest.jpg").write_bytes(jpg)
            self.log("camera", f"photo saved ({plant})")
            self.check_leaf(jpg)
        return ""

    def check_leaf(self, jpg):
        """Run disease detection on a photo. A failure never loses the photo."""
        crop = self.data / "analysis.jpg"
        try:
            result, square = self.detector.analyse_photo(jpg)
            crop.write_bytes(square)
        except Exception as err:      # missing OpenCV or model, unreadable picture, OpenCV errors
            print(f"leaf check failed: {err}", file=sys.stderr)
            result = {"status": "unavailable", "label": None, "confidence": None}
            crop.unlink(missing_ok=True)
        result["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
        text = {"unavailable": "not available", "no_leaf": "no leaf in the box"}.get(result["status"])
        if text is None:
            text = f"{result['label']} ({result['confidence']:.0%})"
            if result["status"] == "uncertain":
                text = "not sure, closest " + text
        with self.lock:
            self.analysis = result
            (self.data / "analysis.json").write_text(json.dumps(result), encoding="utf-8")
            self.log("ai", f"leaf check: {text}")


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, body, kind="application/json"):
            if kind == "application/json":
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            latest = app.data / "latest.jpg"
            analysed = app.data / "analysis.jpg"
            if path == "/":
                self.reply(200, (ROOT / "static" / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif path == "/api/state":
                self.reply(200, app.state())
            elif path == "/frame.jpg" and (frame := app.camera.latest()):
                self.reply(200, frame, "image/jpeg")
            elif path == "/latest.jpg" and latest.exists():
                self.reply(200, latest.read_bytes(), "image/jpeg")
            elif path == "/analysis.jpg" and analysed.exists():
                self.reply(200, analysed.read_bytes(), "image/jpeg")
            else:
                self.reply(404, {"error": "not found"})

        def do_POST(self):
            # JSON only, so a form on another web site cannot switch the pump
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self.reply(415, {"error": "JSON required"})
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 0 < length <= 4096:
                    raise ValueError
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError
            except ValueError:
                return self.reply(400, {"error": "bad request"})
            if self.path == "/api/command":
                error = app.command(body)
            elif self.path == "/api/photo":
                error = app.photo(body.get("plant"))
            else:
                return self.reply(404, {"error": "not found"})
            self.reply(409 if error else 200, {"error": error})

        def log_message(self, *args):
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Smart Irrigation")
    parser.add_argument("--sim", action="store_true", help="simulated hardware")
    parser.add_argument("--lan", action="store_true", help="allow other devices on the network")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    import hardware
    hw = hardware.SimHardware() if args.sim else hardware.PiHardware()
    app = App(hw, ROOT / ("data_sim" if args.sim else "data"))
    server = ThreadingHTTPServer(("0.0.0.0" if args.lan else "127.0.0.1", args.port), make_handler(app))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Dashboard: http://localhost:{args.port}  ({'simulator' if args.sim else 'hardware'})")

    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    try:
        while not stop.is_set():
            app.step()
            stop.wait(1)
    except KeyboardInterrupt:
        pass
    finally:
        app.camera.stop()
        app.controller.close()      # relays off, whatever happened
        server.shutdown()


if __name__ == "__main__":
    main()
