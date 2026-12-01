"""Measure the installed model on pictures it has not been trained on, with the dashboard's code.

    python3 tools/evaluate_model.py <folder>     folder/<class id>/*.jpg

Run it on the Pi to measure what the Pi really does. Needs OpenCV only. Your own labelled leaf
photos work too: sort them into folders named like the class ids in model/tomato_leaf.json.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv2  # noqa: E402

from disease import Detector, leaf_fraction  # noqa: E402


def main():
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    detector = Detector()
    detector._load()
    ids = [c["id"] for c in detector.info["classes"]]
    limit = detector.info["min_confidence"]
    rows, seconds = [], 0.0
    for folder in sorted(Path(sys.argv[1]).iterdir()):
        if folder.name not in ids:
            print("skipped unknown folder", folder.name)
            continue
        for path in sorted(folder.iterdir()):
            image = cv2.imread(str(path))
            if image is None:
                print("unreadable", path)
                continue
            start = time.perf_counter()
            scores = detector.scores(image)
            seconds += time.perf_counter() - start
            guess = int(scores.argmax())
            rows.append((ids.index(folder.name), guess, float(scores[guess]),
                         leaf_fraction(image) < detector.info["min_leaf_fraction"]))
    if not rows:
        sys.exit("no pictures found")

    healthy = ids.index("healthy")
    right = [truth == guess for truth, guess, _, _ in rows]
    present = sorted({r[0] for r in rows})
    print(f"pictures: {len(rows)}, mean time per picture: {1000 * seconds / len(rows):.0f} ms")
    print(f"accuracy (top class): {sum(right) / len(rows):.1%}")
    recalls = []
    for c in present:
        mine = [ok for ok, r in zip(right, rows) if r[0] == c]
        recalls.append(sum(mine) / len(mine))
        print(f"  {ids[c]:24} {sum(mine):5} / {len(mine):<5} {recalls[-1]:.1%}")
    print(f"mean per-class accuracy: {sum(recalls) / len(recalls):.1%}")
    both = [(truth == healthy) == (guess == healthy) for truth, guess, _, _ in rows]
    print(f"healthy vs diseased correct: {sum(both) / len(rows):.1%}")
    kept = [ok for ok, r in zip(right, rows) if r[2] >= limit and not r[3]]
    print(f"threshold {limit}: answered {len(kept) / len(rows):.1%}, "
          f"correct when answered {sum(kept) / max(1, len(kept)):.1%}")
    print(f"rejected as 'no leaf': {sum(r[3] for r in rows)}")
    for name, wanted in (("diseased shown as healthy", False), ("healthy shown as diseased", True)):
        group = [r for r in rows if (r[0] == healthy) == wanted]
        wrong = [r for r in group if r[2] >= limit and not r[3] and (r[1] == healthy) != wanted]
        print(f"{name}: {len(wrong)} of {len(group)}")


if __name__ == "__main__":
    main()
