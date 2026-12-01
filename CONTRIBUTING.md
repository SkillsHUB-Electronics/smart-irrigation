# Contributing

Bug reports, ideas and pull requests are welcome. Please follow the
[code of conduct](CODE_OF_CONDUCT.md).

1. Work on a branch and open a pull request into `main`.
2. Try changes with `python app.py --sim` and run `python -m unittest` before committing.
3. Add a line to `CHANGELOG.md`. Write code, comments and documents in English.
4. A new setting needs a default (and limits if numeric) in `config.py`, and a name and a place in
   `static/index.html`.
5. A new hardware function goes into both `PiHardware` and `SimHardware`.
6. If the wiring or the design changes, update `tools/make_diagrams.py` and run it; after a dashboard
   change run `python tools/readme_screenshots.py`.
7. Do not commit `data/`, passwords, Wi-Fi details or photos of people or private rooms.
