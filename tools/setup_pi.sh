#!/bin/sh
# One-time Raspberry Pi setup: SSH by key only, I2C, camera library.
# Run on the Pi:  sudo sh setup_pi.sh
set -e

[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
home=$(getent passwd "${SUDO_USER:?run with sudo from your own user}" | cut -d: -f6)

# never switch off password login unless a key is already installed
[ -s "$home/.ssh/authorized_keys" ] || { echo "No SSH key installed. Nothing changed."; exit 1; }

printf 'PasswordAuthentication no\nKbdInteractiveAuthentication no\n' > /etc/ssh/sshd_config.d/00-irrigation.conf
sshd -t
systemctl reload ssh

raspi-config nonint do_i2c 0

apt-get update
apt-get install -y python3-opencv

echo "--- result"
sshd -T | grep -E '^(passwordauthentication|kbdinteractiveauthentication) '
ls /dev/i2c-1
python3 -c 'import cv2; print("opencv", cv2.__version__)'
