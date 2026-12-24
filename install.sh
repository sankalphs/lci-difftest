#!/bin/sh
# installs the service for this user; the session bus starts it at the first call
set -e
d=$HOME/.local/share/dbus-1/services; mkdir -p "$d"
printf '[D-BUS Service]\nName=org.example.Clock\nExec=%s %s/clockd.py %s\n' "$(command -v python)" "$PWD" "$1" > "$d/org.example.Clock.service"
gdbus call --session --dest org.freedesktop.DBus --object-path /org/freedesktop/DBus --method org.freedesktop.DBus.ReloadConfig
