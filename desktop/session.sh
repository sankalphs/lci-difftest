#!/bin/bash
# Runs a command in a small desktop session: a display, a session bus and a keyring with one login.
# usage: session.sh x11|wayland <command>. With wayland there is also a compositor that prints the windows it gets.
# Needs Xvfb, xauth, dbus and python3 with venv. In a real desktop session you do not need it.
set -eu
kind=$1; shift
here=$(cd "$(dirname "$0")" && pwd)
d=$(mktemp -d)
python3 -m venv "$d/v"
"$d/v/bin/pip" -q install dbus-next==0.2.3
rc=0
XDG_RUNTIME_DIR=$d D=$d S=$here K=$kind xvfb-run -a dbus-run-session -- bash -c '
  "$D/v/bin/python" "$S/secret_service.py" & p=$!
  if [ "$K" = wayland ]; then
    export WAYLAND_DISPLAY=wayland-0 XDG_SESSION_TYPE=wayland
    python3 "$S/wayland.py" "$D/wayland-0" /dev/stderr & p="$p $!"
  fi
  sleep 3; rc=0
  env -u D -u S -u K "$@" || rc=$?
  kill $p; exit $rc' _ "$@" || rc=$?
rm -r "$d"
exit $rc
