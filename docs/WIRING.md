# Wiring

GPIO numbers are BCM. The Pi's pins are **3.3 V only**.

| Part | Connection |
|---|---|
| ADS1115 | VDD 3.3 V, GND, SDA GPIO2 (pin 3), SCL GPIO3 (pin 5), address 0x48 |
| Soil sensor | VCC **3.3 V**, GND, AOUT → ADS1115 A0 |
| INA219 solar (0x40) | Same I2C; VIN+ panel +, VIN− SCC PV + |
| INA219 load (0x41, A0 bridged) | Same I2C; VIN+ SCC load +, VIN− system + |
| Relay (1 channel) | IN → GPIO17 (pin 11) |
| Water pump | 12 V through the relay contacts, flyback diode across the motor; its water outlet feeds the sprinkler |
| RGB LED, common cathode | R ← GPIO5 (pin 29), G ← GPIO6 (pin 31), B ← GPIO13 (pin 33), **each through its own resistor** (220-330 Ω); cathode → GND (pin 34 or 39) |
| USB camera | Any USB port |
| 7" touch display | Video: micro-HDMI (Pi) → HDMI. Its single micro-USB port → a Pi USB port (power and touch) |

## Power chain

Panel → INA219 #1 → SCC ↔ 12 V battery (fuse next to the battery).
SCC load output → INA219 #2 → two branches:

1. 12 V → 5.1 V buck, **5 A or more** → Pi 5
2. 12 V → relay contact → pump (→ water → sprinkler)

## Check before powering up

- **INA219 limits:** 26 V and ±3.2 A. A panel above about 50 Wp, or the pump starting, can pass
  3.2 A. Check the panel's short-circuit current and the pump's start current; use a
  higher-current monitor if needed.
- **Relay module:** some 5 V modules do not switch reliably from 3.3 V. If a relay works the wrong
  way round, change `RELAY_ACTIVE_LOW` in `config.py`.
- **RGB LED:** this wiring is for a small 5 mm LED or LED module. Never connect a power LED (1 W or
  more) or several LEDs straight to a GPIO pin; those need transistors and their own supply. A single
  small LED is an indicator, not enough light to help a plant grow.
- Set the buck converter to the right voltage **before** connecting the Pi.
- **USB current:** the display and camera are both powered by the Pi. With a buck converter, see
  "Power from a buck converter" in [SETUP_PI.md](SETUP_PI.md).

## Battery size (estimate, not measured)

12 V × 7 Ah = 84 Wh, of which about half should be used on a lead-acid battery. Pi 5, display and
camera draw roughly 8–12 W, so expect about **3–4 hours without sun**, less with the grow light.
Running through the night needs a much larger battery (40 Ah or more).
