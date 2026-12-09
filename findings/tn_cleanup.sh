#!/bin/bash
# TN cleanup: delete the TN scratch dirs in %TEMP% and WSL. Prints what is left.
cd "$TEMP" || exit 1
for d in tn-bin tn-state tn-state-base tn-state-race tn-state-vm tn-vx tn-vx-base tn-vz tn-work \
         tn_bodies.txt tn_closed.json tn_concval_win.json tn_runnum_win.json tn_titles.txt tn_checked.txt tn_v.sh; do
  [ -e "$d" ] || continue
  rm -rf "$d" 2>/dev/null || cmd //c "rd /s /q $d" 2>/dev/null
  [ -e "$d" ] && echo "LEFT $d" || echo "deleted $d"
done
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-26.04 bash -c 'cd /var/tmp || exit 1; chmod -R u+w tn-state tn-state-base tn-state-vm tn-state-race tn-work tn-work-base tn-work-vmseed tn-vx tn-vz 2>/dev/null; rm -rf tn-state tn-state-base tn-state-vm tn-state-race tn-work tn-work-base tn-work-vmseed tn-vx tn-vz tn_concval_linux.json /tmp/tn-bin; ls -d /var/tmp/tn* /tmp/tn* 2>/dev/null | sed "s/^/LEFT wsl /"; echo wsl-done'
echo CLEANUP-DONE
