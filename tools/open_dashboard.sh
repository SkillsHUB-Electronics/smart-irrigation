#!/bin/sh
# Open the dashboard in a normal window (title bar with minimize and close).
until curl -sf -o /dev/null http://localhost:8000; do sleep 2; done
exec chromium --app=http://localhost:8000 --start-maximized \
    --user-data-dir="$HOME/.config/irrigation-dashboard" \
    --password-store=basic --no-first-run --noerrdialogs
