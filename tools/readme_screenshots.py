"""Regenerate the dashboard screenshots in docs/images/ from the simulator.

    python tools/readme_screenshots.py

No hardware needed. The camera picture is a drawn illustration, so nothing from a real room is
published. Needs Edge or Chrome.
"""
import sys
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

import app as application          # noqa: E402
import hardware                    # noqa: E402
from diagram import render         # noqa: E402

PORT = 8021


def illustration(folder):
    leaves = "".join(
        f'<g transform="translate({x} {y}) rotate({a}) scale({s})"><path d="M0 0C40-60 140-60 200 0C140 60 40 60 0 0Z" fill="{c}"/>'
        f'<path d="M0 0H185M50 0l30-26M50 0l30 26M100 0l30-24M100 0l30 24" stroke="#cdeab8" stroke-width="3" fill="none"/></g>'
        for x, y, a, s, c in ((640, 420, -150, 1.5, "#3f9b34"), (640, 420, -35, 1.6, "#4bae3a"), (640, 330, -100, 1.2, "#58b843"),
                              (640, 480, 165, 1.3, "#2f8f2b"), (640, 470, 10, 1.3, "#3f9b34")))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720"><rect width="1280" height="720" fill="#dfe9d8"/>'
           '<path d="M0 560Q320 500 640 560T1280 550V720H0Z" fill="#8a5a37"/><path d="M640 640V260" stroke="#3f7f2a" stroke-width="18"/>'
           f'{leaves}<circle cx="560" cy="520" r="46" fill="#e8321f"/><circle cx="735" cy="535" r="40" fill="#f0452c"/>'
           '<text x="30" y="50" font-family="Segoe UI" font-size="28" fill="#566573">Illustration (simulator)</text></svg>')
    source = Path(folder) / "leaf.svg"
    source.write_text(svg, encoding="utf-8")
    return render(source, Path(folder) / "leaf.png").read_bytes()


class StillCamera:
    def __init__(self, picture):
        self.picture = picture

    def read(self):
        time.sleep(0.05)
        return "frame"

    def jpeg(self, frame, width=None):
        return self.picture          # browsers recognise the PNG bytes

    def release(self):
        pass


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        picture = illustration(folder)
        hw = hardware.SimHardware()
        hw.open_camera = lambda: StillCamera(picture)
        hw.power = lambda: {"pv": {"v": 18.2, "a": 1.12}, "load": {"v": 12.84, "a": 0.86}}
        app = application.App(hw, Path(folder) / "data")
        app.camera.IDLE_SEC = 600
        server = ThreadingHTTPServer(("127.0.0.1", PORT), application.make_handler(app))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        app.command({"cmd": "settings", "values": {"panel_wp": 50}})
        app.step()
        app.camera.start()
        # no photo is taken: a "diagnosis" of a drawn illustration would mislead

        def shot(page, name, auto=True):
            app.command({"cmd": "settings", "values": {"auto": auto}})
            app.step()
            out = ROOT / "docs" / "images" / f"{name}.png"
            capture(f"http://127.0.0.1:{PORT}/#{page}", out, folder)
            print("saved", out.name)

        shot("home", "screen_dashboard")
        shot("camera", "screen_camera")
        shot("test", "screen_test", auto=False)
        shot("settings", "screen_settings")
        app.camera.stop()
        server.shutdown()
        app.db.close()


def capture(url, out, folder):
    import subprocess
    browsers = (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    browser = next(b for b in browsers if Path(b).exists())
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    f"--user-data-dir={folder}/profile-{out.stem}", "--window-size=1024,538",
                    "--virtual-time-budget=6000", f"--screenshot={out}", url], capture_output=True, timeout=90)


if __name__ == "__main__":
    main()
