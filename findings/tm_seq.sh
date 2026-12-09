#!/bin/bash
# TM batch 3 (Windows host): lci sequences with the main build 4b225af1, private state.
# Usage: bash findings/tm_seq.sh [part...]   parts: wb lcdrive weplan wuslot wtwr
cd /d/Coding/lci-difftest || exit 1
R=/d/Coding/lci-difftest
T="$(cygpath -u "$TEMP")"
B="$T/tm-bin"
S="$T/tm-state"
W="$T/tm-seq"
mkdir -p "$W" "$S/state" "$S/tools" "$S/actions" "$T/tm-tmp"
export PATH="$B:$PATH" LCI="$(cygpath -w "$B/lci.exe")"
export LCI_STATE_DIR="$(cygpath -w "$S/state")" LCI_TOOL_CACHE="$(cygpath -w "$S/tools")" LCI_ACTIONS_DIR="$(cygpath -w "$S/actions")"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
lci version | head -1
python -c "import shutil;print(shutil.which('lci'))"
mem() { powershell.exe -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)' | tr -d '\r'; }
for part in "$@"; do
  echo "##### $part (free $(mem) MB)"
  case $part in
    wb) python -u $R/findings/tm_wb.py "$(cygpath -w "$W/wb")" --os-policy all ;;
    lcdrive) python -u $R/findings/wg_lcdrive.py wg-min-lcdrive lowdrive "$(cygpath -w "$W/lcdrive-windows.json")" --parallel 1 ;;
    weplan) PY=python sh $R/findings/we_plan.sh "$W/weplan" ;;
    wuslot) TEMP="$(cygpath -w "$T/tm-tmp")" TMP="$(cygpath -w "$T/tm-tmp")" DIFFTEST_WORK="$(cygpath -w "$W/wuslot")" \
              python -u $R/findings/wu_slot.py local wu-min-slot win-tm ;;
    wtwr) rm -rf "$W/wtwr"; mkdir -p "$W/wtwr"
          git clone -q -b fx/wt-min-wr https://github.com/sankalphs/lci-difftest "$W/wtwr/win" || exit 1
          git -C "$W/wtwr/win" tag wt-x1
          WT_POLICY=all python -u $R/findings/wt_wr.py "$(cygpath -w "$W/wtwr/win")" "$(cygpath -w "$B/lci.exe")" wt-x1 48019648427 ;;
    tag) python -u $R/findings/tm_tag.py "$(cygpath -w "$W/tag")" "$LCI" --os-policy all ;;
    weplan2) sed 's/python3/python/g' $R/findings/tm_weplan2.sh > "$W/weplan2.sh"; bash "$W/weplan2.sh" "$W/weplan" lci ;;
    long) rm -rf /d/tmwl; git clone -q -b fx/wu-long2 https://github.com/sankalphs/lci-difftest /d/tmwl/r || exit 1
          git -C /d/tmwl/r branch --unset-upstream; git -C /d/tmwl/r update-ref -d refs/remotes/origin/fx/wu-long2
          for mode in iso shared; do
            a=(); [ $mode = iso ] && a=(--isolate)
            (cd /d/tmwl/r && TEMP="$(cygpath -w "$T/tm-tmp")" TMP="$(cygpath -w "$T/tm-tmp")" lci run --json --os-policy strict --no-cache --parallel 1 "${a[@]}" > "$W/long-$mode.json")
            echo "long $mode exit=$?"; python -c "import json,sys;d=json.load(open(sys.argv[1]));print(d.get('ok'),json.dumps(d.get('error'))[:300])" "$(cygpath -w "$W/long-$mode.json")"
          done ;;
  esac
done
echo SEQ-END
