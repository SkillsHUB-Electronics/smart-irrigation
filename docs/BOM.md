# Bill of materials

One system, one plant. A spreadsheet copy is in [BOM.csv](BOM.csv). Prices are not listed.
Pins and connections are in [WIRING.md](WIRING.md).

## Main components

| No | Part | Specification | Qty |
|---|---|---|---|
| 1 | Single-board computer | Raspberry Pi 5 | 1 |
| 2 | microSD card | 16 GB or more, Raspberry Pi OS 64-bit | 1 |
| 3 | Touch display | 7", 1024 × 600, HDMI video, one micro-USB port for power and touch | 1 |
| 4 | USB camera | UVC, 1280 × 720 | 1 |
| 5 | Soil moisture sensor | Capacitive v2, analog output | 1 |
| 6 | Analog-to-digital converter | ADS1115 module, I2C address 0x48 | 1 |
| 7 | Current and voltage monitor | INA219 module; addresses 0x40 and 0x41 (bridge A0 on one) | 2 |
| 8 | Relay module | 1 channel, usable with a 3.3 V input | 1 |
| 9 | Water pump | DC 12 V | 1 |
| 10 | Sprinkler | Fits the pump outlet | 1 |
| 11 | RGB LED | Common cathode, 5 mm or module (not a power LED) | 1 |

## Power

| No | Part | Specification | Qty |
|---|---|---|---|
| 12 | Solar panel | For a 12 V system; check short-circuit current against the INA219 limit | 1 |
| 13 | Solar charge controller | 12 V, with load output | 1 |
| 14 | Battery | 12 V 7 Ah (lead-acid assumed) | 1 |
| 15 | Buck converter | 12 V to 5.1 V, 5 A or more, USB-C output or lead | 1 |
| 16 | Fuse and holder | Next to the battery; rating to suit the pump and wiring (for example 10 A) | 1 |

## Small parts and cables

| No | Part | Specification | Qty |
|---|---|---|---|
| 17 | Resistor | 220–330 Ω, for the RGB LED (not needed if the module has them) | 3 |
| 18 | Diode | Flyback diode across the pump, rated above the pump current | 1 |
| 19 | HDMI cable | micro-HDMI (Pi) to HDMI (display) | 1 |
| 20 | USB cable | USB-A to micro-USB, data capable (display power and touch) | 1 |
| 21 | Jumper wires | For the GPIO header and I2C | 1 set |
| 22 | Power wire and terminals | Thick enough for the pump and battery current | 1 set |

## Mechanical and plant

| No | Part | Specification | Qty |
|---|---|---|---|
| 23 | Water tank and tubing | For the pump and sprinkler | 1 set |
| 24 | Pot, soil and tomato plant | | 1 |
| 25 | Enclosure | Keeps electronics away from water and sun | 1 |
| 26 | Cooler for the Pi 5 | Recommended, especially in a closed box | 1 |

## Setup only

Not part of the finished system: official 5 V 5 A power supply (first boot and bench work), keyboard,
mouse, and a PC to write the SD card.

## Notes

- The INA219 modules measure at most **26 V and about 3.2 A**. A large panel or a pump start current
  can exceed this; check before connecting.
- A 7 Ah battery is small for this load (about 3–4 hours without sun, estimate). Use 40 Ah or more to
  run overnight.
- Items 16–26 are needed to build the system safely; adapt ratings to the parts you actually buy.
