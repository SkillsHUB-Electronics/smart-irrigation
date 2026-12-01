"""Tomato leaf disease check, offline, on the CPU with OpenCV.

The model looks at ONE leaf in the middle of the photo. It cannot check stems, and it always
prefers one of its known classes, so a weak or implausible result is reported as such.
See docs/ai-model.md for the data, the licences and the measured accuracy.
"""
import json
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent / "model"


class Detector:
    def __init__(self, model_dir=MODEL_DIR):
        self.model_dir = Path(model_dir)
        self.net = self.info = None

    def _load(self):
        if self.net is None:
            import cv2          # imported here so the simulator runs without OpenCV
            self.info = json.loads((self.model_dir / "tomato_leaf.json").read_text(encoding="utf-8"))
            self.net = cv2.dnn.readNetFromONNX(str(self.model_dir / "tomato_leaf.onnx"))

    def analyse_photo(self, jpg):
        """Check the guide square of a camera photo. Returns (result, JPEG of that square)."""
        import cv2
        import numpy
        self._load()
        image = cv2.imdecode(numpy.frombuffer(jpg, numpy.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("photo cannot be read")
        square = center_square(image, self.info["guide_fraction"])
        ok, data = cv2.imencode(".jpg", cv2.resize(square, (320, 320), interpolation=cv2.INTER_AREA))
        return self.analyse(square), data.tobytes()

    def analyse(self, image):
        """image = BGR array of one leaf. Returns {"status", "label", "confidence"}.

        status: "healthy", "disease", "uncertain" (model not sure) or "no_leaf".
        """
        self._load()
        if leaf_fraction(image) < self.info["min_leaf_fraction"]:
            return {"status": "no_leaf", "label": None, "confidence": None}
        scores = self.scores(image)
        best = max(range(len(scores)), key=scores.__getitem__)
        entry = self.info["classes"][best]
        confidence = float(scores[best])
        if confidence < self.info["min_confidence"]:
            status = "uncertain"
        else:
            status = "healthy" if entry["id"] == "healthy" else "disease"
        return {"status": status, "label": entry["name"], "confidence": round(confidence, 3)}

    def scores(self, image):
        """One probability per class, in the order of the model's class list."""
        import cv2
        self._load()
        size = self.info["input_size"]
        small = cv2.resize(center_square(image), (size, size), interpolation=cv2.INTER_AREA)
        # normalisation and softmax are part of the model
        self.net.setInput(cv2.dnn.blobFromImage(small, 1.0, (size, size), swapRB=True))
        return self.net.forward()[0]


def center_square(image, fraction=1.0):
    height, width = image.shape[:2]
    side = round(min(height, width) * fraction)
    top, left = (height - side) // 2, (width - side) // 2
    return image[top:top + side, left:left + side]


def leaf_fraction(image):
    """Share of pixels with a leaf-like colour (brown through yellow to green).

    A rough guard against checking an empty scene; it does not recognise leaves.
    """
    import cv2
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (8, 40, 30), (95, 255, 255))
    return cv2.countNonZero(mask) / mask.size
