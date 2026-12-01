"""Live camera: one thread owns the device and keeps the newest frame."""
import threading
import time


class Camera:
    IDLE_SEC = 15        # switch off when nobody has asked for a frame this long

    def __init__(self, hw):
        self.hw = hw
        self.lock = threading.Lock()          # start / stop
        self.fresh = threading.Condition()    # new frame
        self.thread = None
        self.quit = threading.Event()
        self.preview = self.frame = self.encode = None
        self.seq = 0
        self.watched = 0.0

    @property
    def on(self):
        return self.thread is not None and self.thread.is_alive() and not self.quit.is_set()

    def start(self):
        """Returns an error text, or "" when the camera is running."""
        with self.lock:
            self.watched = time.monotonic()
            if self.on:
                return ""
            if self.thread:
                self.thread.join(timeout=5)
            device = self.hw.open_camera()
            if device is None:
                return "camera not available"
            self.encode = device.jpeg
            self.quit = threading.Event()
            self.thread = threading.Thread(target=self._run, args=(device, self.quit), daemon=True)
            self.thread.start()
            return ""

    def stop(self):
        with self.lock:
            self.quit.set()
            if self.thread:
                self.thread.join(timeout=5)

    def _run(self, device, quit):
        failures = 0
        try:
            while not quit.is_set() and failures < 20 and time.monotonic() - self.watched < self.IDLE_SEC:
                frame = device.read()
                if frame is None:
                    failures += 1
                else:
                    failures = 0
                    preview = device.jpeg(frame, 640)
                    with self.fresh:
                        self.preview, self.frame = preview, frame
                        self.seq += 1
                        self.fresh.notify_all()
                quit.wait(0.1)
        finally:
            quit.set()
            with self.fresh:
                self.preview = self.frame = None
                self.fresh.notify_all()
            device.release()

    def latest(self):
        """Newest preview JPEG, or None."""
        self.watched = time.monotonic()
        return self.preview

    def snapshot(self, timeout=5):
        """Full-size JPEG of the next frame, or None."""
        self.watched = time.monotonic()
        with self.fresh:
            seq = self.seq
            self.fresh.wait_for(lambda: self.seq > seq or self.quit.is_set(), timeout)
            frame = self.frame if self.seq > seq else None
        return None if frame is None else self.encode(frame)
