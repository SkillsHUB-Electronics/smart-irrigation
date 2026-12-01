<p align="center">
  <img src="docs/brand/logo.svg" width="460" alt="Smart Irrigation">
</p>

<p align="center">
  <b>Solar-powered automatic watering and plant monitoring for tomato, with a touch dashboard on a Raspberry Pi 5.</b>
</p>

<p align="center">
  The system reads the soil moisture, runs a water pump and sprinkler when the plant is dry, watches the
  solar panel and battery, checks a tomato leaf for disease (experimental), and shows a live camera view on a 7" touch
  screen or any browser on the same network.<br>
  <i>A miniature, table-top project. By SkillsHUB Electronics.</i>
</p>

<p align="center">
  <a href="https://github.com/SkillsHUB-Electronics/smart-irrigation/actions/workflows/ci.yml"><img alt="CI status" src="https://img.shields.io/github/actions/workflow/status/SkillsHUB-Electronics/smart-irrigation/ci.yml?style=flat-square&label=CI"></a>
  <img alt="Runs on Raspberry Pi 5" src="https://img.shields.io/badge/runs%20on-Raspberry%20Pi%205-0b7a2c?style=flat-square&logo=raspberrypi&logoColor=white">
  <img alt="Written in Python" src="https://img.shields.io/badge/written%20in-Python%203-13923a?style=flat-square&logo=python&logoColor=white">
  <img alt="Status: prototype" src="https://img.shields.io/badge/status-prototype-d97706?style=flat-square">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-0b7a2c?style=flat-square"></a>
</p>

<p align="center">
  <img src="docs/images/screen_dashboard.png" width="100%" alt="The Dashboard page: soil moisture gauge, watering, pump and light status, live camera, AI plant analysis card, power readings and recent events">
  <br><sub><b>Dashboard.</b> Soil, camera, power and events at a glance on a 7" screen.</sub>
</p>

<p align="center">
  <a href="#a-tour">A tour</a> ·
  <a href="#what-works-today">What works today</a> ·
  <a href="#leaf-check">Leaf check</a> ·
  <a href="#system-design">System design</a> ·
  <a href="#hardware">Hardware</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#documentation">Documentation</a> ·
  <a href="#safety">Safety</a> ·
  <a href="#license-and-credits">License</a>
</p>

## A tour

Screenshots are the real dashboard running in **simulator mode**, made by
[`tools/readme_screenshots.py`](tools/readme_screenshots.py). The readings are simulated and the camera
picture is a drawn illustration.

<table>
<tr>
<td width="50%" valign="top"><img src="docs/images/screen_dashboard.png" width="100%" alt="Dashboard page"><p align="center"><sub><b>Dashboard.</b> Status, live view, power and the last events.</sub></p></td>
<td width="50%" valign="top"><img src="docs/images/screen_camera.png" width="100%" alt="Camera page with a large live view, a dashed box for the leaf, Stop Camera and Take Photo buttons"><p align="center"><sub><b>Camera.</b> Large live view with a guide box for one leaf; photos are saved on the Pi.</sub></p></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/images/screen_test.png" width="100%" alt="Test page with pump and RGB LED buttons, soil moisture and two INA219 readings"><p align="center"><sub><b>Test.</b> Try each output alone and watch the sensors. System Check lists what answers.</sub></p></td>
<td width="50%" valign="top"><img src="docs/images/screen_settings.png" width="100%" alt="Settings page with Auto and Manual mode, soil calibration, watering times, light schedule and solar power values"><p align="center"><sub><b>Settings.</b> Auto or Manual, calibration, watering limits, light schedule and power values.</sub></p></td>
</tr>
</table>

## What works today

| Area | Highlights | Tested on hardware |
|---|---|---|
| **Watering** | Auto mode from soil moisture, soak wait, longest run and daily limit | Not yet |
| **Manual test** | Pump (10 s at most) and RGB LED, one at a time | LED yes, pump not yet |
| **Power** | Solar and load voltage, current and power from two INA219; low-battery lock | Modules answer; power wiring not yet |
| **Camera** | Live view, start/stop, photos; switches off when not watched | Yes |
| **Dashboard** | Four pages, fixed 7" layout, touch friendly | Yes |
| **Leaf check** (experimental) | 10 classes from one tomato **leaf**, offline on the Pi | Runs on the Pi; **not yet tried on a real leaf** |
| **Simulator** | The whole program on any PC, no hardware | Yes |

## Leaf check

Take a photo with one tomato leaf inside the dashed box. A MobileNetV2 model runs **offline on the
Pi** and reports one of 9 diseases or pests, or healthy. It does not check stems or fruit.

| Measured on pictures not used for training | Field-like web photos (69) | Lab photos (3,639) |
|---|---|---|
| Correct class | **63.8 %** | 99.4 % |
| Photos answered (confidence at least 85 %) | 39 % | 96 % |
| Correct when answered | 92.6 % (25 of 27) | 99.9 % |

**Use the field-like column.** The test set is small (63.8 % could be about 52–74 %), nothing has
been measured with this camera yet, and other green or brown objects can get a confident wrong
answer. Treat a result as a hint to look closer, never as a diagnosis. Details, data sets and
licenses: [docs/ai-model.md](docs/ai-model.md).

## System design

### Block diagram

![System block diagram](docs/images/block_diagram.svg)

### Watering flowchart

<p align="center"><img src="docs/images/flowchart_watering.svg" width="70%" alt="Flowchart of one control cycle"></p>

### Leaf check flowchart

<p align="center"><img src="docs/images/flowchart_leaf_check.svg" width="75%" alt="Flowchart of the leaf check after Take Photo"></p>

### Software architecture

![Software architecture](docs/images/software_architecture.svg)

The diagrams are generated by [`tools/make_diagrams.py`](tools/make_diagrams.py), which refuses to
save a layout with overlapping shapes, lines or labels.

## Hardware

| Part | Notes |
|---|---|
| Raspberry Pi 5 | Raspberry Pi OS 64-bit |
| 7" HDMI touch display, 1024 × 600 | Video by HDMI, power and touch by USB |
| USB camera | 1280 × 720 |
| Capacitive soil moisture sensor v2 | Analog output |
| ADS1115 | Needed because the Pi has no analog input |
| 1-channel relay, 12 V DC pump, sprinkler | The pump feeds the sprinkler |
| RGB LED, common cathode | GPIO5, 6, 13, each with its own resistor |
| 2 × INA219 | Solar side and load side |
| Solar panel, charge controller, 12 V 7 Ah battery | Fuse next to the battery |
| Buck converter 12 V → 5.1 V, 5 A or more | Supplies the Pi |

The full part list, with cables and small parts, is in [docs/BOM.md](docs/BOM.md)
([CSV](docs/BOM.csv)). Pins and the power chain are in [docs/WIRING.md](docs/WIRING.md).

## Quick start

**On any computer, without hardware** (Python 3.11 or newer, no extra packages):

```bash
git clone https://github.com/SkillsHUB-Electronics/smart-irrigation
cd smart-irrigation
python app.py --sim          # then open http://localhost:8000
python -m unittest
```

**On the Raspberry Pi**, follow [docs/SETUP_PI.md](docs/SETUP_PI.md): install the packages, then

```bash
sh tools/enable_autostart.sh
```

## Documentation

| Document | Content |
|---|---|
| [Bill of materials](docs/BOM.md) | Part list with specifications and quantities |
| [Raspberry Pi setup](docs/SETUP_PI.md) | OS, packages, start at boot, remote access |
| [Wiring](docs/WIRING.md) | Pins, power chain, checks before power-up, battery estimate |
| [Architecture](docs/ARCHITECTURE.md) | Files, control rules, HTTP API |
| [Leaf check model](docs/ai-model.md) | Accuracy, data sets, licenses, retraining |
| [Hardware test](docs/TESTING.md) | Step-by-step checklist for first power-up |
| [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) | What changed and what is next |
| [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) | How to help and how to report problems |

## Safety

- A 12 V battery can deliver very high current: fit a fuse next to it, and keep water away from the electronics.
- There is **no tank level sensor**; the run-time limits are the only protection against a dry pump.
- The dashboard has **no password**. It listens only on the Pi unless installed with `--lan`; then anyone
  on the same network can run the pump and see the camera.
- A 7 Ah battery is small: about 3–4 hours without sun (estimate, not measured).

## License and credits

Source code under the [MIT License](LICENSE). Copyright (c) 2026 SkillsHUB Electronics.
**The model files in [`model/`](model) are not MIT:** treat them as CC BY-SA 3.0 (trained on PlantVillage,
CC BY-SA 3.0, and PlantDoc, CC BY 4.0). See [docs/ai-model.md](docs/ai-model.md).
Third-party parts keep their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

<p align="center"><sub>Made by <a href="https://github.com/SkillsHUB-Electronics">SkillsHUB Electronics</a>.</sub></p>
