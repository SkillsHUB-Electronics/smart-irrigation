# Changelog

Format based on [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added
- Offline tomato leaf disease check (10 classes, leaves only): every photo is checked and the result
  and confidence are shown on the dashboard and logged. 63.8 % correct class on 69 held-out
  PlantDoc pictures; see `docs/ai-model.md`
- Dashed guide square on the live view; training and evaluation scripts
- Leaf check flowchart

## [0.2.0] - 2026-12-01

### Added
- Professional README with screenshots, block diagram, watering flowchart and architecture diagram
- MIT license, community files and CI
- Bill of materials (`docs/BOM.md`, `docs/BOM.csv`)
- Live camera view with start/stop on the dashboard; the camera switches off when not watched
- Desktop and menu shortcut "Smart Irrigation"
- Optional network access (`enable_autostart.sh --lan`)
- New light dashboard design (gauge, large camera, power and event cards); AI analysis card is a
  placeholder until detection exists
- Redesigned Settings page; Auto/Manual can only be changed there (the dashboard just shows it)
- Redesigned Camera and Test pages; the pump test now runs 10 s unless switched off
- Auto/Manual mode switch and a Test tab for every input and output

### Changed
- The dashboard opens in a normal window (minimize and close) instead of kiosk mode
- A common-cathode RGB LED on GPIO5, 6 and 13 replaces the WS2812 strip; no 5 V buck is needed

## [0.1.0] - 2026-12-01

First version. Tested with unit tests and the simulator only.

### Added
- Automatic and manual watering from one soil sensor (tomato), one pump relay feeding the sprinkler
- Run-time limits, soak wait and low-battery protection
- Scheduled WS2812 grow light
- Solar and load monitoring with two INA219
- Plant photo capture
- Pi setup script and start-at-boot script
- 1024×600 web dashboard and simulator mode
- Block diagram, wiring, setup, architecture and hardware test documents
