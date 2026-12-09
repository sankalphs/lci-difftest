#!/bin/bash
# UO: remove WSL scratch dirs of the UO sweep (fixed literal paths only).
rm -rf /tmp/uo-bin /var/tmp/uo-state /var/tmp/uo-work /var/tmp/uo-work-base /var/tmp/uo-vz \
  /var/tmp/uo-ua-work /var/tmp/uo-ud /var/tmp/uo-vx /var/tmp/uo-twice-c
rm -f /var/tmp/uo-twice-*.json /var/tmp/uo-twice-c.twice-*.json
ls -d /tmp/uo* /var/tmp/uo* 2>/dev/null || echo "WSL clean"
