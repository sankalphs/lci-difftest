#!/usr/bin/env bash
# TO chunk 4: special drivers (one lci run at a time). Windows parts from Git Bash, WSL parts as script files.
cd /d/Coding/lci-difftest || exit 1
W() { MSYS_NO_PATHCONV=1 MSYS2_ENV_CONV_EXCL='*' wsl -d Ubuntu-26.04 "$@"; }
F=/mnt/d/Coding/lci-difftest/findings
export LCI="$TEMP/to-bin/lci.exe" LCI_STATE_DIR='D:\to-scratch\to-state\state' LCI_TOOL_CACHE='D:\to-scratch\to-state\tools' LCI_ACTIONS_DIR='D:\to-scratch\to-state\actions'
mkfree() { powershell.exe -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'; }
echo "free MB $(mkfree)"
echo "######## extras: #377 lfs, #376 pkgat2, #373 labels-win"
python findings/to_tool.py win yr-min-lfs yo-min-labels-win
python findings/to_tool.py both yr-min-pkgat2
echo "######## #301-#307 run part"
bash findings/to_xx.sh "$LCI" run > findings/out_to_xx_run_win.log 2>&1
W bash $F/to_xx_wsl.sh run $F/out_to_xx_run_wsl.log
echo "######## #319 direct"
python findings/to_direct.py yd-min-oidc out/to-direct-yd-min-oidc-win.json
W bash $F/to_wsl.sh python3 $F/to_direct.py yd-min-oidc /mnt/d/Coding/lci-difftest/out/to-direct-yd-min-oidc-linux.json
echo "######## #391-#393 yx"
for fx in yx-min-coenull yx-min-iferrrt yx-min-notsuccess; do python findings/to_yx.py local $fx windows; python findings/to_yx.py wsl $fx; done
echo "######## #389 #390 yv"
python findings/to_tool.py --yv both yv-min-subbump yv-min-attr
echo "######## #147"
python findings/to_tool.py both zc-min-co-filter tl-sparse yh-min-ref-iso
echo "######## #380-#382 yq"
W bash $F/to_yq.sh > findings/out_to_yq_wsl.log 2>&1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'D:\Coding\lci-difftest\findings\to_yq.ps1' > findings/out_to_yq_win.log 2>&1
echo "######## #374 yp"
mkdir -p /d/to-scratch/yp
TEMP='D:\to-scratch\to-tmp' TMP='D:\to-scratch\to-tmp' LCI_STATE_DIR='D:\to-scratch\to-state\yp-state' bash findings/to_yp1.sh /d/to-scratch/yp > findings/out_to_yp_win.log 2>&1
W bash $F/to_yp_wsl.sh > findings/out_to_yp_wsl.log 2>&1
echo "######## #342-#344 yi"
TEMP='D:\to-scratch\to-tmp' TMP='D:\to-scratch\to-tmp' bash findings/to_yi.sh /d/to-scratch/yi pr > findings/out_to_yi_win.log 2>&1
W bash $F/to_wsl.sh env LCI=/tmp/to-bin/lci bash $F/to_yi.sh /var/tmp/to-yi > findings/out_to_yi_wsl.log 2>&1
echo "######## #379 delrepo"
bash findings/to_delrepo.sh "$LCI" /d/to-scratch/delrepo > findings/out_to_delrepo_win.log 2>&1
echo "######## #571 #572 ud"
mkdir -p out/to-ud
python findings/to_ud.py 'D:\to-scratch\ud' out/to-ud/win 571
python findings/to_ud.py 'D:\to-scratch\ud' out/to-ud/win 572
W bash $F/to_wsl.sh python3 $F/to_ud.py /var/tmp/to-ud /mnt/d/Coding/lci-difftest/out/to-ud/linux 571
W bash $F/to_wsl.sh python3 $F/to_ud.py /var/tmp/to-ud /mnt/d/Coding/lci-difftest/out/to-ud/linux 572
echo "######## #561 vz, #562-#566 ua"
python findings/to_vz.py linux vz-keys2
python findings/to_ua.py win ua-min-dup-pip ua-min-dup-pip2 ua-min-tc-cd ua-min-tc-env ua-min-venv
python findings/to_ua.py linux ua-min-tc-cd ua-min-venv
echo "free MB $(mkfree)"
echo CHUNK4 DONE
