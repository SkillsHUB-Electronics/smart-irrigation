#!/bin/sh
# Start the program and the dashboard window at every boot (needs desktop auto-login),
# and add "Smart Irrigation" to the desktop and the application menu.
# Run on the Pi as your normal user, without sudo:  sh tools/enable_autostart.sh
# Add --lan to let other devices open the dashboard (there is NO password).
set -e
[ "$(id -u)" != 0 ] || { echo "Run without sudo."; exit 1; }
case "${1:-}" in ""|--lan) ;; *) echo "Unknown option: $1"; exit 1;; esac
dir=$(cd "$(dirname "$0")/.." && pwd)
apps="$HOME/.local/share/applications"
mkdir -p "$HOME/.config/systemd/user" "$HOME/.config/autostart" "$HOME/Desktop" "$apps"

cat > "$HOME/.config/systemd/user/irrigation.service" <<EOF
[Unit]
Description=Smart Irrigation

[Service]
WorkingDirectory=$dir
ExecStart=/usr/bin/python3 app.py ${1:-}
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF

for entry in "$HOME/.config/autostart/irrigation-kiosk.desktop" \
             "$HOME/Desktop/smart-irrigation.desktop" \
             "$apps/smart-irrigation.desktop"; do
    cat > "$entry" <<EOF
[Desktop Entry]
Type=Application
Name=Smart Irrigation
Exec=sh "$dir/tools/open_dashboard.sh"
Icon=chromium
Terminal=false
Categories=Utility;
EOF
    chmod +x "$entry"
done

systemctl --user daemon-reload
systemctl --user enable irrigation
systemctl --user restart irrigation
echo "Autostart installed for $dir"
