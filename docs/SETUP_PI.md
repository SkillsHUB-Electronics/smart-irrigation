# Raspberry Pi 5 setup

## 1. Operating system

Use **Raspberry Pi OS (64-bit)**. It is built on Debian and includes the Raspberry Pi 5 drivers;
a plain Debian image is not an official option for the Pi 5.

1. Install [Raspberry Pi Imager](https://www.raspberrypi.com/software/) on a computer.
2. Choose *Raspberry Pi 5* → *Raspberry Pi OS (64-bit)* → your SD card (16 GB or more).
   **Everything on the card is erased**, so check the drive name and size.
3. In the customisation step set the user name, password, Wi-Fi and, if wanted, SSH.
   Never commit these to the repository.
4. Write, wait for verification, put the card in the Pi.

## Remote access and one-time setup

Create the user, password and Wi-Fi with the first-boot wizard on the Pi. Then, from a Windows PC,
install your SSH public key (you are asked for the Pi password once):

```powershell
Get-Content "$env:USERPROFILE\.ssh\id_ed25519_irrigation.pub" | ssh pi@raspberrypi.local 'umask 077; mkdir -p ~/.ssh; tr -d \\r >> ~/.ssh/authorized_keys'
```

Copy `tools/setup_pi.sh` to the Pi and run it there. It turns off SSH password login, enables I2C
and installs OpenCV:

```bash
sudo sh setup_pi.sh
```

Keep the private key on the PC and never commit it.

If the 7" screen stays black, first reseat the HDMI cable. The panel can also be forced by adding
`video=HDMI-A-1:1024x600M@60D` to the single line in `/boot/firmware/cmdline.txt`.

## 2. Interfaces and packages

```bash
sudo raspi-config nonint do_i2c 0
```

```bash
sudo apt update && sudo apt install -y git i2c-tools python3-gpiozero python3-lgpio python3-smbus2 python3-opencv
```

## 3. Get and run the code

```bash
git clone <your repository URL> smart-irrigation && cd smart-irrigation
```

```bash
python3 app.py
```

`i2cdetect -y 1` should show `40`, `41` and `48`.

## 4. Start at boot

With desktop auto-login enabled, run as your normal user (no `sudo`):

```bash
sh tools/enable_autostart.sh
```

It installs a user service `irrigation`, opens the dashboard in a maximized window when the desktop
starts, and adds a **Smart Irrigation** shortcut to the desktop and menu. Minimizing or closing the
window does not stop watering: the service keeps running.

To open the dashboard from another device at `http://raspberrypi.local:8000`, install with:

```bash
sh tools/enable_autostart.sh --lan
```

**There is no password:** anyone on the same network can run the pump, change settings and see the
camera. Run the command again without `--lan` to close it. Useful commands:

```bash
systemctl --user status irrigation
```

```bash
systemctl --user stop irrigation
```

```bash
systemctl --user disable irrigation
```

To also stop the dashboard window from opening at boot, delete
`~/.config/autostart/irrigation-kiosk.desktop`.

## Power from a buck converter

The Pi cannot negotiate 5 A with a buck converter. Add `usb_max_current_enable=1` to
`/boot/firmware/config.txt` **only** if the converter really delivers 5 A. Without it the USB ports are limited to 600 mA in
total, which may be too little for the touch display and camera together.
