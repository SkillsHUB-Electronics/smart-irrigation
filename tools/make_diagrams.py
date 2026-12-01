"""Regenerate the diagrams in docs/images/.   python tools/make_diagrams.py [--png]"""
import sys
from pathlib import Path

from diagram import Diagram, render

OUT = Path(__file__).resolve().parent.parent / "docs" / "images"


def block_diagram():
    d = Diagram(1350, 780, "Smart Irrigation – System Block Diagram")
    d.zone("Power supply", 15, 46, 1320, 308, "power")
    d.zone("Input", 15, 405, 420, 338, "input", "bottom")
    d.zone("Processing", 445, 405, 190, 338, "process", "bottom")
    d.zone("Output", 645, 405, 690, 338, "output", "bottom")

    def box(name, x, y, title, sub=""):
        d.box(name, x, y, 160, 60, title, sub)

    box("solar", 40, 80, "Solar Panel", "rating set in UI")
    box("ina1", 250, 80, "INA219 #1", "solar, 0x40")
    box("scc", 460, 80, "SCC", "charge controller")
    box("ina2", 720, 80, "INA219 #2", "load, 0x41")
    box("battery", 40, 170, "Battery", "12 V 7 Ah + fuse")
    box("buck", 460, 285, "Buck 5.1 V", "5 A or more")
    box("soil", 40, 425, "Soil Sensor", "capacitive v2, analog")
    box("ads", 250, 425, "ADS1115", "ADC, 0x48")
    box("camera", 250, 535, "USB Camera", "tomato leaves")
    d.box("pi", 460, 425, 160, 290, "Raspberry Pi 5",
          "Watering control\nGrow light schedule\nBattery protection\nDashboard and log\nLeaf check", shape="core")
    box("relay", 720, 425, "Relay", "1 channel")
    box("pump", 930, 425, "Water Pump", "DC 12 V")
    box("sprinkler", 1140, 425, "Sprinkler", "fed by the pump")
    box("led", 720, 520, "RGB LED", "common cathode")
    box("display", 720, 655, '7" Display', "touch, 1024×600")

    d.edge("solar.right", "ina1.left", kind="power")
    d.edge("ina1.right", "scc.left", kind="power")
    d.edge("scc.right", "ina2.left", kind="power")
    d.edge("battery.right", "scc.bottom", kind="power", both=True)
    d.edge("ina2.bottom", "relay.top", kind="power", label="12 V", at=(826, 245))
    d.edge((800, 258), "buck.top", via=[(540, None)], kind="power")
    d.edge("buck.bottom", "pi.top", kind="power")
    d.edge("ina1.bottom", "pi.top:0.1875", via=[(None, 375), (490, None)], label="I2C", at=(350, 300))
    d.edge("ina2.bottom:0.1875", "pi.top:0.8125", via=[(None, 375), (590, None)], label="I2C", at=(732, 320))
    d.edge("soil.right", "ads.left", label="analog")
    d.edge("ads.right", "pi.left:0.103", label="I2C")
    d.edge("camera.right", "pi.left:0.483", label="USB")
    d.edge("pi.right:0.103", "relay.left", label="GPIO17")
    d.edge("relay.right", "pump.left", kind="power", label="12 V")
    d.edge("pump.right", "sprinkler.left", kind="water", label="water")
    d.edge("pi.right:0.431", "led.left", label="GPIO5/6/13")
    d.edge("pi.right:0.845", "display.left:0.25", kind="power", label="USB")
    d.edge("pi.right:0.948", "display.left:0.75", label="HDMI")
    d.legend(30, 762, [("power", "Power"), ("signal", "Signal / data"), ("water", "Water")])
    d.note(1320, 767, "A dot is a joint, a small arc is a crossing. Common ground not drawn.", "end")
    return d


def watering_flowchart():
    d = Diagram(760, 1260, "Watering Control – one cycle per second")
    x, w, side = 150, 260, 480

    def rect(name, y, title, shape="rect", h=62, left=x):
        d.box(name, left, y, w if left == x else 230, h, title, shape=shape)

    rect("start", 60, "Start of cycle", "terminator", 48)
    rect("read", 150, "Read soil sensor,\nsolar and load power", "io")
    rect("battery", 252, "Set or clear the\nbattery lock")
    rect("stop", 354, "Stop the pump if its\ntime is up or locked")
    rect("auto", 456, "Mode is AUTO?", "decision", 96)
    rect("dry", 596, "Soil below the\nthreshold?", "decision", 96)
    rect("idle", 736, "Soak time over\nand pump off?", "decision", 96)
    rect("ok", 876, "Battery and daily\nlimit OK?", "decision", 96)
    rect("water", 1016, "Run the pump and\nstart the soak wait")
    rect("light", 1118, "Set the RGB LED\n(schedule or test)")
    d.box("end", x + 50, 1212, w - 100, 40, "Wait 1 s", shape="terminator")
    rect("manual", 473, "Manual: only tests\nfrom the Test page", left=side)

    chain = ["start", "read", "battery", "stop", "auto"]
    for a, b in zip(chain, chain[1:]):
        d.edge(f"{a}.bottom", f"{b}.top", kind="flow")
    for a, b in (("auto", "dry"), ("dry", "idle"), ("idle", "ok"), ("ok", "water")):
        d.edge(f"{a}.bottom", f"{b}.top", kind="flow", label="yes")
    d.edge("water.bottom", "light.top", kind="flow")
    d.edge("light.bottom", "end.top", kind="flow")
    d.edge("auto.right", "manual.left", kind="flow", label="no")
    d.edge("manual.right", "light.right", via=[(735, None), (None, 1149)], kind="flow")
    for name in ("dry", "idle", "ok"):
        d.edge(f"{name}.right", "light.right", via=[(735, None), (None, 1149)], kind="flow", label="no")
    d.edge("end.left", "start.left", via=[(70, None), (None, 84)], kind="flow")
    return d


def leaf_check_flowchart():
    d = Diagram(840, 1030, "Leaf Check – what happens after Take Photo")
    x, w = 150, 260

    def box(name, y, title, shape="rect", h=62, left=x, width=w):
        d.box(name, left, y, width, h, title, shape=shape)

    box("start", 60, "Take Photo", "terminator", 48)
    box("photo", 150, "White LED on,\ntake and save the photo", "io")
    box("crop", 252, "Cut out the square\ninside the guide box")
    box("leaf", 354, "Enough leaf\ncolour?", "decision", 96)
    box("model", 494, "Run the model on\nthe Raspberry Pi")
    box("sure", 596, "Confidence at\nleast 85 %?", "decision", 96)
    box("healthy", 736, "Best class is\nhealthy?", "decision", 96)
    box("good", 876, "Result: looks healthy")
    box("show", 972, "Show on the card and log", "terminator", 44)
    box("noleaf", 371, "Result: no leaf found", left=490, width=220)
    box("unsure", 613, "Result: not sure", left=490, width=220)
    box("sick", 753, "Result:\npossible disease", left=490, width=220)

    for a, b in (("start", "photo"), ("photo", "crop"), ("crop", "leaf"), ("model", "sure"), ("good", "show")):
        d.edge(f"{a}.bottom", f"{b}.top", kind="flow")
    for a, b in (("leaf", "model"), ("sure", "healthy"), ("healthy", "good")):
        d.edge(f"{a}.bottom", f"{b}.top", kind="flow", label="yes")
    for a, b in (("leaf", "noleaf"), ("sure", "unsure"), ("healthy", "sick")):
        d.edge(f"{a}.right", f"{b}.left", kind="flow", label="no")
    for name in ("noleaf", "unsure", "sick"):
        d.edge(f"{name}.right", "show.right", via=[(780, None), (None, 994)], kind="flow")
    return d


def software_architecture():
    d = Diagram(1270, 540, "Software Architecture")
    d.zone("Users", 15, 55, 200, 460, "input", "bottom")
    d.zone("Python program on the Raspberry Pi", 275, 55, 720, 460, "process", "bottom")
    d.zone("Devices and files", 1055, 55, 200, 460, "output", "bottom")

    def box(name, x, y, title, sub=""):
        d.box(name, x, y, 170, 62, title, sub)

    box("screen", 30, 170, '7" touch screen', "app window")
    box("pc", 30, 270, "PC browser", "same network")
    box("ui", 290, 220, "Dashboard", "static/index.html")
    d.box("app", 550, 90, 170, 300, "app.py", "HTTP server\ncontrol loop\nlog and photos", shape="core")
    box("controller", 810, 90, "controller.py", "all decisions")
    box("camera", 810, 230, "camera.py", "live view, photos")
    box("disease", 810, 325, "disease.py", "leaf check")
    box("hardware", 1070, 90, "hardware.py", "relay, LED, sensors")
    box("usb", 1070, 230, "USB camera", "/dev/video0")
    box("model", 1070, 325, "Leaf model", "ONNX file")
    box("data", 550, 425, "data/", "settings, log, photos")

    d.edge("screen.right", "ui.left:0.25")
    d.edge("pc.right", "ui.left:0.75")
    d.edge("ui.right", "app.left:0.537", label="HTTP", both=True)
    d.edge("app.right:0.103", "controller.left")
    d.edge("app.right:0.57", "camera.left")
    d.edge("app.right:0.887", "disease.left")
    d.edge("controller.right", "hardware.left", both=True)
    d.edge("camera.right", "usb.left", both=True)
    d.edge("disease.right", "model.left")
    d.edge("app.bottom", "data.top", both=True)
    return d


if __name__ == "__main__":
    for name, build in (("block_diagram", block_diagram), ("flowchart_watering", watering_flowchart),
                        ("flowchart_leaf_check", leaf_check_flowchart),
                        ("software_architecture", software_architecture)):
        build().save(OUT / f"{name}.svg")
        if "--png" in sys.argv:
            render(OUT / f"{name}.svg")
