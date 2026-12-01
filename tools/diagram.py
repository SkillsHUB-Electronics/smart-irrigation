"""Block diagrams and flowcharts as clean SVG, with an automatic overlap check.

    d = Diagram(900, 500, "Title")
    d.box("a", 40, 80, 180, 60, "Sensor", "analog")
    d.box("b", 300, 80, 180, 60, "Controller", shape="core")
    d.edge("a.right", "b.left", label="I2C")
    d.save("out.svg")          # refuses to save while anything overlaps
    render("out.svg")          # PNG for visual inspection

Coordinates are pixels. Edges are orthogonal only. Labels are placed automatically
unless `at=(x, y)` is given. Crossing lines get a small arc ("hop").
"""
import subprocess
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

ZONES = {"power": "#fdf3ec", "input": "#eef4fb", "process": "#e9f6ee", "output": "#f4f1fa",
         "neutral": "#f4f6f5"}
KINDS = {"signal": ("#1f6fb2", 2, ""), "power": ("#c0392b", 2.5, ""),
         "water": ("#148f77", 3, "7 4"), "flow": ("#34495e", 2, "")}
HOP = 6


def width_of(text, size, bold=False):
    return len(text) * size * (0.60 if bold else 0.54)


def overlap(a, b, pad=0):
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad


class Diagram:
    def __init__(self, width, height, title="", font="Segoe UI, Arial, sans-serif"):
        self.w, self.h, self.title, self.font = width, height, title, font
        self.zones, self.boxes, self.edges, self.legends, self.notes = [], {}, [], [], []

    # ---- content --------------------------------------------------------------
    def zone(self, label, x, y, w, h, tone="neutral", label_at="top"):
        self.zones.append((label, x, y, w, h, tone, label_at))

    def box(self, name, x, y, w, h, title, sub="", shape="rect"):
        """shape: rect, core, decision, terminator, io. `title` and `sub` may contain \\n."""
        if name in self.boxes:
            raise ValueError(f"duplicate box {name}")
        self.boxes[name] = dict(x=x, y=y, w=w, h=h, title=title.split("\n"),
                                sub=sub.split("\n") if sub else [], shape=shape)

    def edge(self, src, dst, via=(), kind="signal", label="", at=None, both=False):
        """src/dst: "box.side" or "box.side:0.3" (side = left/right/top/bottom) or (x, y).
        via: corner points; use None to keep the previous coordinate, e.g. (None, 200)."""
        self.edges.append(dict(src=src, dst=dst, via=list(via), kind=kind, label=label, at=at, both=both))

    def legend(self, x, y, items):
        """items: [(kind, text), ...]"""
        self.legends.append((x, y, items))

    def note(self, x, y, text, anchor="start"):
        self.notes.append((x, y, text, anchor))

    # ---- geometry -------------------------------------------------------------
    def _anchor(self, ref):
        if isinstance(ref, tuple):
            return ref, None
        name, side = ref.split(".", 1)
        side, _, frac = side.partition(":")
        frac = float(frac) if frac else 0.5
        b = self.boxes[name]
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        point = {"left": (x, y + h * frac), "right": (x + w, y + h * frac),
                 "top": (x + w * frac, y), "bottom": (x + w * frac, y + h)}[side]
        return point, side

    def _route(self, e):
        start, s_side = self._anchor(e["src"])
        end, d_side = self._anchor(e["dst"])
        points = [start]
        for x, y in e["via"]:
            points.append((points[-1][0] if x is None else x, points[-1][1] if y is None else y))
        last = points[-1]
        if last[0] != end[0] and last[1] != end[1]:
            flat = ("left", "right")
            if len(points) > 1:
                points.append((end[0], last[1]) if d_side in ("top", "bottom") else (last[0], end[1]))
            elif s_side in flat and d_side not in flat:
                points.append((end[0], last[1]))
            elif s_side not in flat and d_side in flat:
                points.append((last[0], end[1]))
            elif s_side in flat:
                mid = (last[0] + end[0]) / 2
                points += [(mid, last[1]), (mid, end[1])]
            else:
                mid = (last[1] + end[1]) / 2
                points += [(last[0], mid), (end[0], mid)]
        points.append(end)
        return [p for i, p in enumerate(points) if i == 0 or p != points[i - 1]]

    @staticmethod
    def _segments(points):
        return list(zip(points, points[1:]))

    def _label_rect(self, text, cx, cy):
        w = width_of(text, 12)
        return (cx - w / 2 - 2, cy - 10, cx + w / 2 + 2, cy + 4)

    def _place_labels(self, routes, problems):
        placed = []
        boxes = [(b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]) for b in self.boxes.values()]
        lines = [(min(a[0], b[0]) - 1, min(a[1], b[1]) - 1, max(a[0], b[0]) + 1, max(a[1], b[1]) + 1)
                 for pts in routes for a, b in self._segments(pts)]

        def free(rect):
            return (rect[0] >= 0 and rect[1] >= 0 and rect[2] <= self.w and rect[3] <= self.h
                    and not any(overlap(rect, other) for other in boxes + lines + placed))

        result = []
        for e, pts in zip(self.edges, routes):
            if not e["label"]:
                result.append(None)
                continue
            half = width_of(e["label"], 12) / 2 + 5
            candidates = [e["at"]] if e["at"] else []
            if not e["at"] and e["kind"] == "flow":
                # a "yes"/"no" belongs next to the shape the line leaves
                (ax, ay), (bx, by) = pts[0], pts[1]
                if ay == by:
                    x = ax + (half + 6 if bx > ax else -half - 6)
                    candidates += [(x, ay - 6), (x, ay + 15)]
                else:
                    y = ay + (16 if by > ay else -8)
                    candidates += [(ax + half, y), (ax - half, y)]
            if not e["at"]:
                by_length = sorted(self._segments(pts), key=lambda s: -(abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1])))
                for (ax, ay), (bx, by) in by_length:
                    for t in (0.5, 0.35, 0.65, 0.2, 0.8):
                        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                        candidates += ([(x, y - 6), (x, y + 15)] if ay == by else
                                       [(x + half, y + 4), (x - half, y + 4)])
            spot = next((c for c in candidates if free(self._label_rect(e["label"], *c))), None)
            if spot is None:
                problems.append(f"no free place for label '{e['label']}' ({e['src']} -> {e['dst']}): "
                                "widen the gap, or set at=(x, y)")
                spot = candidates[0]
            placed.append(self._label_rect(e["label"], *spot))
            result.append(spot)
        return result

    # ---- checks ---------------------------------------------------------------
    def _check(self, routes):
        problems = []
        items = list(self.boxes.items())
        for i, (name, b) in enumerate(items):
            rect = (b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"])
            if rect[0] < 0 or rect[1] < 0 or rect[2] > self.w or rect[3] > self.h:
                problems.append(f"box {name} leaves the canvas")
            for other, c in items[i + 1:]:
                if overlap(rect, (c["x"], c["y"], c["x"] + c["w"], c["y"] + c["h"]), pad=8):
                    problems.append(f"boxes {name} and {other} overlap or are closer than 8 px")
            room = b["w"] * (0.66 if b["shape"] == "decision" else 1) - (24 if b["shape"] == "io" else 12)
            for line in b["title"]:
                if width_of(line, 15, True) > room:
                    problems.append(f"box {name}: title '{line}' is too wide (widen to about "
                                    f"{int(width_of(line, 15, True) * b['w'] / room) + 8} px or break the line)")
            for line in b["sub"]:
                if width_of(line, 12.5) > room:
                    problems.append(f"box {name}: text '{line}' is too wide")
            if len(b["title"]) * 18 + len(b["sub"]) * 16 > b["h"] - 8:
                problems.append(f"box {name}: too much text for height {b['h']}")

        segs = []
        for n, (e, pts) in enumerate(zip(self.edges, routes)):
            tag = f"{e['src']} -> {e['dst']}"
            for a, b in self._segments(pts):
                if a[0] != b[0] and a[1] != b[1]:
                    problems.append(f"edge {tag} has a diagonal segment {a} {b}")
                lo = (min(a[0], b[0]), min(a[1], b[1]))
                hi = (max(a[0], b[0]), max(a[1], b[1]))
                if lo[0] < 0 or lo[1] < 0 or hi[0] > self.w or hi[1] > self.h:
                    problems.append(f"edge {tag} leaves the canvas")
                for name, box in self.boxes.items():
                    if (lo[0] < box["x"] + box["w"] - 1 and hi[0] > box["x"] + 1
                            and lo[1] < box["y"] + box["h"] - 1 and hi[1] > box["y"] + 1):
                        problems.append(f"edge {tag} runs through box {name}: reroute with via=")
                segs.append((n, a, b))
        # two unrelated edges drawn on top of each other cannot be told apart
        for i, (n, a, b) in enumerate(segs):
            for m, c, d in segs[i + 1:]:
                e, f = self.edges[n], self.edges[m]
                if n == m or e["src"] == f["src"] or e["dst"] == f["dst"]:
                    continue
                for axis, other in ((0, 1), (1, 0)):
                    if a[other] == b[other] == c[other] == d[other]:
                        if min(max(a[axis], b[axis]), max(c[axis], d[axis])) - max(min(a[axis], b[axis]), min(c[axis], d[axis])) > 3:
                            problems.append(f"edges {e['src']} -> {e['dst']} and {f['src']} -> {f['dst']} lie on top of each other")
        return problems, segs

    def _hops(self, segs):
        hops = {}
        for n, a, b in segs:
            if a[0] != b[0]:
                continue
            for m, c, d in segs:
                if c[1] != d[1] or n == m or self.edges[n]["src"] == self.edges[m]["src"] \
                        or self.edges[n]["dst"] == self.edges[m]["dst"]:
                    continue
                if min(c[0], d[0]) + HOP < a[0] < max(c[0], d[0]) - HOP and min(a[1], b[1]) + HOP < c[1] < max(a[1], b[1]) - HOP:
                    hops.setdefault((n, a, b), []).append(c[1])
        return hops

    # ---- drawing --------------------------------------------------------------
    def svg(self):
        routes = [self._route(e) for e in self.edges]
        problems, segs = self._check(routes)
        spots = self._place_labels(routes, problems)
        hops = self._hops(segs)
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
               f'height="{self.h}" font-family="{self.font}">', f"<title>{escape(self.title)}</title><defs>"]
        for kind, (colour, _, _) in KINDS.items():
            out.append(f'<marker id="m-{kind}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="12" markerHeight="12" '
                       f'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{colour}"/></marker>')
        out.append(f'</defs><rect width="{self.w}" height="{self.h}" fill="#ffffff"/>')

        def text(x, y, s, size=12, fill="#1b2631", anchor="middle", weight=400, spacing=0):
            out.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
                       f'font-weight="{weight}" letter-spacing="{spacing}">{escape(s)}</text>')

        if self.title:
            text(self.w / 2, 32, self.title, 22, weight=600)
        for label, x, y, w, h, tone, where in self.zones:
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{ZONES[tone]}"/>')
            text(x + 14, y + 20 if where == "top" else y + h - 10, label.upper(), 13, "#6b7785", "start", 700, 2)

        for n, (e, pts) in enumerate(zip(self.edges, routes)):
            colour, thick, dash = KINDS[e["kind"]]
            d = [f"M{pts[0][0]:g} {pts[0][1]:g}"]
            for a, b in self._segments(pts):
                ys = sorted(hops.get((n, a, b), []), reverse=b[1] < a[1])
                way = 1 if b[1] > a[1] else -1
                for y in ys:
                    d.append(f"V{y - way * HOP:g}A{HOP} {HOP} 0 0 {1 if way > 0 else 0} {a[0]:g} {y + way * HOP:g}")
                d.append(f"L{b[0]:g} {b[1]:g}")
            start = f' marker-start="url(#m-{e["kind"]})"' if e["both"] else ""
            end = "" if isinstance(e["dst"], tuple) else f' marker-end="url(#m-{e["kind"]})"'
            dashes = f' stroke-dasharray="{dash}"' if dash else ""
            out.append(f'<path d="{"".join(d)}" fill="none" stroke="{colour}" stroke-width="{thick}"{dashes}{start}{end}/>')
            for ref, p in ((e["src"], pts[0]), (e["dst"], pts[-1])):
                if isinstance(ref, tuple):
                    out.append(f'<circle cx="{p[0]:g}" cy="{p[1]:g}" r="4.5" fill="{colour}"/>')

        for b in self.boxes.values():
            x, y, w, h, shape = b["x"], b["y"], b["w"], b["h"], b["shape"]
            stroke, thick, fill = ("#1e7d4b", 2.5, "#ffffff") if shape == "core" else ("#34495e", 1.5, "#ffffff")
            style = f'fill="{fill}" stroke="{stroke}" stroke-width="{thick}"'
            if shape == "decision":
                style = 'fill="#fff8e6" stroke="#b7791f" stroke-width="1.5"'
                out.append(f'<path d="M{x + w / 2} {y}L{x + w} {y + h / 2}L{x + w / 2} {y + h}L{x} {y + h / 2}Z" {style}/>')
            elif shape == "io":
                out.append(f'<path d="M{x + 14} {y}H{x + w}L{x + w - 14} {y + h}H{x}Z" {style}/>')
            else:
                if shape == "terminator":
                    style = 'fill="#e9f6ee" stroke="#1e7d4b" stroke-width="1.5"'
                out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2 if shape == "terminator" else 8}" {style}/>')
            total = len(b["title"]) * 18 + len(b["sub"]) * 16
            line_y = y + (h - total) / 2 + 14
            for line in b["title"]:
                text(x + w / 2, line_y, line, 15, weight=600)
                line_y += 18
            for line in b["sub"]:
                text(x + w / 2, line_y - 1, line, 12.5, "#566573")
                line_y += 16

        for e, spot in zip(self.edges, spots):
            if spot:
                text(spot[0], spot[1], e["label"], 12, KINDS[e["kind"]][0])
        for x, y, items in self.legends:
            for kind, label in items:
                colour, thick, dash = KINDS[kind]
                out.append(f'<path d="M{x} {y}H{x + 40}" stroke="{colour}" stroke-width="{thick}" '
                           f'stroke-dasharray="{dash}" marker-end="url(#m-{kind})"/>')
                text(x + 50, y + 4, label, 13, anchor="start")
                x += 80 + width_of(label, 13)
        for x, y, note, anchor in self.notes:
            text(x, y, note, 12.5, "#566573", anchor)
        out.append("</svg>")
        return "\n".join(out), problems, sum(len(v) for v in hops.values())

    def save(self, path, strict=True):
        body, problems, crossings = self.svg()
        for p in problems:
            print("PROBLEM:", p)
        if problems and strict:
            raise SystemExit(f"{len(problems)} problem(s) in {path}: fix the layout, nothing saved")
        Path(path).write_text(body + "\n", encoding="utf-8", newline="\n")
        print(f"saved {path}: {len(self.boxes)} boxes, {len(self.edges)} edges, {crossings} line crossing(s)")


def render(svg_path, png_path=None):
    """PNG screenshot with headless Edge or Chrome, so the result can be looked at."""
    import re
    import shutil
    svg_path = Path(svg_path).resolve()
    png_path = Path(png_path or Path(tempfile.gettempdir()) / (svg_path.stem + ".png")).resolve()
    w, h = re.search(r'width="(\d+)" height="(\d+)"', svg_path.read_text(encoding="utf-8")).groups()
    browsers = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                shutil.which("chromium"), shutil.which("google-chrome")]
    browser = next((b for b in browsers if b and Path(b).exists()), None)
    if not browser:
        print("no browser found, open the SVG by hand")
        return None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={profile}", f"--window-size={w},{h}",
                        f"--screenshot={png_path}", svg_path.as_uri()], capture_output=True, timeout=90)
    print("rendered", png_path)
    return png_path
