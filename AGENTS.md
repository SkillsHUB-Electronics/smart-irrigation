# Notes for coding agents

- Python standard library for the program; hardware libraries are imported only inside
  `PiHardware` and the camera, so everything runs with `python app.py --sim`.
- Run `python -m unittest` before finishing.
- All decisions live in `controller.py`; add new hardware calls to both `PiHardware` and `SimHardware`.
- The dashboard is one offline file with a fixed 1024×538 layout; do not add external resources.
- Safety rules to keep: pump runs are limited, tests only in Manual mode, a broken sensor never waters.
- Diagrams: edit `tools/make_diagrams.py`, never the SVG files by hand. Screenshots:
  `python tools/readme_screenshots.py`.
- Do not show invented sensor values or AI results.
- Never commit passwords, keys, Wi-Fi details, `data/` or training data sets.
- Code, comments and documents are in English.
