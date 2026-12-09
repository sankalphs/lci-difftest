#!/usr/bin/env bash
# TO chunk 2: flaky repeats (#308, #570), ue on Windows (#573), then #320-#350 fixtures.
cd /d/Coding/lci-difftest || exit 1
T="python findings/to_tool.py"
for r in r1 r2 r3; do $T --tag $r both ub-min-stderrmask; done
for r in r2 r3; do $T --tag $r both xy-min-sharedpipe; done
$T --tag osh win ue-dwholestrat -- --os-policy host
$T both yc-cache-oldref yc-min-oldref yc-min-post-coe yc-min-post-path yc-min-save-empty yc-min-pathlines yc-min-keybytes yc-min-home yc-min-filedir
$T wsl yc-min-dirmode2 yf-min-symdotdot
$T both yf-min-relpath yf-min-relshell yf-min-wdspace yg-min-maindir yg-min-inputcoll ye-min-canceltm yh-min-ref yh-min-depth
$T win yj-min-cp437
$T both yj-min-qerr yk-min-steps yk-min-nodes yk-min-cdepth yk-min-timeout
echo CHUNK2 DONE
