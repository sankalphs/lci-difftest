#!/bin/sh
# Stand-in: a container has no systemd. Writes down each call, then does what a machine with the unit would say.
echo "$(id -un) $*" >> /var/tmp/systemctl.calls 2>/dev/null
case " $* " in *" is-active "*) echo active;; *" is-enabled "*) echo enabled;; esac
exit 0
