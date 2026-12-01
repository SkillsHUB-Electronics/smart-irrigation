# Architecture

One Python process on the Pi: a control loop (once a second) and a small web server. Only the
standard library is needed apart from the hardware drivers.

| File | Role |
|---|---|
| `app.py` | Start-up, control loop, HTTP server, SQLite log, photos |
| `controller.py` | All decisions; no hardware access of its own, so it can be tested |
| `camera.py` | Live camera thread, shared by the live view and photos |
| `hardware.py` | `PiHardware` and `SimHardware` with the same methods |
| `disease.py`, `model/` | Tomato leaf check with OpenCV ([details](ai-model.md)) |
| `tools/train_model.py`, `tools/evaluate_model.py` | Train on a PC, measure accuracy |
| `config.py` | Pins, I2C addresses, default settings and limits |
| `static/index.html` | Dashboard, no external libraries (works offline); fixed 1024x538 layout on every device |
| `test_irrigation.py` | Unit tests |

## Control rules

- The soil is dry when its moisture is below the threshold. This starts one run of `water_sec`,
  then the system waits `soak_min`.
- One run never exceeds `max_run_sec`; all runs together never exceed `daily_max_sec` per day.
  There is no tank level sensor, so these limits are the dry-run protection.
- A sensor voltage outside 0.3–3.25 V, or a silent ADC, is an error and never starts watering.
  A broken sensor that still gives a plausible voltage cannot be detected.
- Load voltage below `batt_low_v` for 5 readings stops the pump and light until `batt_ok_v`.
  If the load INA219 does not answer, this protection is inactive.
- **Manual mode** (`auto` off) stops automatic watering and enables the Test tab: a pump run of at
  most 10 s and fixed LED colours. Tests ignore the battery and daily locks so wiring can be checked without
  the power section. Switching back to Auto ends every test.
- The relay is switched off on a normal exit (Ctrl+C or `systemctl --user stop irrigation`).

## Camera

The camera is off until started on the dashboard. It switches off by itself 15 s after the last
live view stops asking for frames (window minimized or closed, Settings tab), to save power.

## Data

`data/` (or `data_sim/` for the simulator) holds `settings.json`, `log.db`, `photos/<plant>/` and
the last leaf check (`analysis.json`, `analysis.jpg`).
It is not committed to git.

## HTTP API

| Request | Body | Result |
|---|---|---|
| `GET /api/state` | | Readings, outputs, settings, last 20 events |
| `POST /api/command` | `{"cmd":"relay","name":"pump","on":true}` | Manual control |
| `POST /api/command` | `{"cmd":"settings","values":{...}}` | Change settings |
| `POST /api/photo` | `{"plant":"tomato"}` | Take and save a photo |
| `POST /api/command` | `{"cmd":"camera","on":true}` | Start or stop the camera |
| `POST /api/command` | `{"cmd":"test","device":"pump"}` or `{"cmd":"test","device":"led","colour":"red"}` | Manual mode only |
| `GET /frame.jpg` | | Newest live frame (404 while the camera is off) |
| `GET /latest.jpg` | | Last photo |
| `GET /analysis.jpg` | | Square checked by the last leaf check |

POST requests need `Content-Type: application/json` and return `{"error": ""}` on success
(HTTP 409 with a message when refused). There is no authentication.

## Leaf check

Every photo is also checked for tomato leaf disease; `/api/state` returns the last result as
`analysis` (`status`, `label`, `confidence`, `time`). A failed check never loses the photo. See
[ai-model.md](ai-model.md). Stems are not checked.
