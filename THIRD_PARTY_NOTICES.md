# Third-party notices

No third-party source code is copied into this repository. The program uses the following, installed
separately, each under its own license:

| Component | Used for |
|---|---|
| Python | Runs the program |
| gpiozero, lgpio | Relay and LED on the Raspberry Pi |
| smbus2 | ADS1115 and INA219 over I2C |
| OpenCV | Camera and leaf check |
| NumPy | Leaf check |
| Raspberry Pi OS, Chromium | Operating system and dashboard window |

Tools used only to train the leaf model on a PC (PyTorch, torchvision, Pillow) are not needed on the
Raspberry Pi. Data sets and pretrained weights used for the model, with their licenses and
attribution, are listed in [docs/ai-model.md](docs/ai-model.md). The model files in `model/` should
be treated as CC BY-SA 3.0, not MIT (see there).

The icons and illustrations in the dashboard and documents were drawn for this project.
