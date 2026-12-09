#!/bin/bash
# TS: special checks, one lci run at a time (run from Git Bash in D:\Coding\lci-difftest after the ts_tool batches).
# Usage: bash findings/ts_after.sh [part...]   parts: xk yv uy reuse home vardup
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
memgate() {
  for i in $(seq 1 60); do
    m=$(powershell.exe -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)' | tr -d '\r')
    [ "${m:-0}" -ge 1500 ] && return 0
    echo "LOWMEM $m MB, waiting"; sleep 30
  done
}
WSLRUN() { MSYS_NO_PATHCONV=1 MSYS2_ENV_CONV_EXCL='*' wsl -d Ubuntu-26.04 "$@"; }
parts="${*:-xk yv uy reuse home vardup}"
for p in $parts; do
  echo "=== part $p"
  case $p in
    xk)
      for fx in up-min-lit up-min-ghidx up-load1 up-val2 up-min-srvnum2 us-fuzz1 us-fuzz2 ta-min-rev ta-refs; do
        memgate; python findings/ts_up.py local "$fx" tsmain all
      done ;;
    yv)
      memgate; python findings/ts_tool.py --yv both uk-gl-none uk-gl-nomap uk-gl-bad uk-gl-bad2 uk-gl-case uk-gl-nourl uk-gl-empty ;;
    uy)
      memgate; python findings/ts_tool.py wsl uy-jobout uy-jobout2 uy-jobout3 ;;
    reuse)
      for fx in vz-hk vz-hksnap; do
        a=''; [ $fx = vz-hksnap ] && a='--isolate'
        memgate; echo "--- linux $fx"
        WSLRUN -e bash -c "TS_ARGS='$a' bash /mnt/d/Coding/lci-difftest/findings/ts_wsl.sh bash /mnt/d/Coding/lci-difftest/findings/ts_twice_fresh.sh $fx"
        memgate; echo "--- windows $fx"
        TS_ARGS="$a" TS_WIN=1 PY=python LCI="$TEMP/ts-bin/lci.exe" LCI_ACTIONS_DIR="$TEMP/ts-state/actions" bash findings/ts_twice_fresh.sh $fx
      done ;;
    home)
      memgate
      powershell.exe -NoProfile -Command 'foreach ($n in "HOME","MSYSTEM","EXEPATH","PLINK_PROTOCOL") { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }; if ($env:HOME) { "HOME still set" }; python findings/ts_tool.py win uu-min-homepath uu-homepath' ;;
    vardup)
      memgate; echo "--- windows"
      LCI="$TEMP/ts-bin/lci.exe" LCI_STATE_DIR="$TEMP/ts-state/state" LCI_ACTIONS_DIR="$TEMP/ts-state/actions" PY=python bash findings/ts_vardup.sh "$(cygpath -u "$TEMP")/ts-vardup"
      memgate; echo "--- linux"
      WSLRUN -e bash /mnt/d/Coding/lci-difftest/findings/ts_wsl.sh bash /mnt/d/Coding/lci-difftest/findings/ts_vardup.sh /var/tmp/ts-vardup ;;
  esac
done
echo "=== ts_after done"
