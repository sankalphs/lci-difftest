#!/bin/bash
# TM batch 3 (WSL): lci sequences with the main build 4b225af1, private state.
# Usage: MSYS_NO_PATHCONV=1 wsl -d Ubuntu-26.04 bash /mnt/d/Coding/lci-difftest/findings/tm_seq_wsl.sh [part...]
# parts: wb weplan wuslot wtwr fifo reqdef
R=/mnt/d/Coding/lci-difftest
S=/var/tmp/tm-state
W=/var/tmp/tm-seq
[ -x /tmp/tm-bin/lci ] || { mkdir -p /tmp/tm-bin && cp ${WTEMP:?set WTEMP to the Windows TEMP as a /mnt/c path}/tm-bin/lci-linux /tmp/tm-bin/lci && chmod +x /tmp/tm-bin/lci; }
export PATH="/tmp/tm-bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LCI=/tmp/tm-bin/lci LCI_STATE_DIR=$S/state LCI_TOOL_CACHE=$S/tools LCI_ACTIONS_DIR=$S/actions
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
mkdir -p $S/state $S/tools $S/actions $W /var/tmp/tm-tmp
cd $W || exit 1
lci version | head -1
for part in "$@"; do
  echo "##### $part"
  case $part in
    wb) python3 -u $R/findings/tm_wb.py $W/wb ;;
    weplan) sh $R/findings/we_plan.sh $W/weplan ;;
    wuslot) TMPDIR=/var/tmp/tm-tmp DIFFTEST_WORK=$W/wuslot python3 -u $R/findings/wu_slot.py local wu-min-slot linux-tm ;;
    wtwr) rm -rf $W/wtwr; mkdir -p $W/wtwr
          git clone -q -b fx/wt-min-wr https://github.com/sankalphs/lci-difftest $W/wtwr/lin || exit 1
          git -C $W/wtwr/lin tag wt-x1
          python3 -u $R/findings/wt_wr.py $W/wtwr/lin /tmp/tm-bin/lci wt-x1 48019648427 ;;
    fifo) m=$(python3 -c "import json;m=json.load(open('$R/out/wj-min-sumfifo/meta.json'));print(m['branch'],m['sha'])")
          set -- $m
          mkdir -p $R/out/tm-main/wj-min-sumfifo
          cp $R/out/wj-min-sumfifo/meta.json $R/out/wj-min-sumfifo/gh.json $R/out/tm-main/wj-min-sumfifo/
          DIFFTEST_WORK=$W/fifo timeout -k 10 420 python3 $R/harness/local.py https://github.com/sankalphs/lci-difftest.git "$1" "$2" \
            $R/out/tm-main/wj-min-sumfifo/linux.json --parallel 1
          echo "fifo exit=$?"; pkill -f "$W/fifo" 2>/dev/null; true ;;
    reqdef) rm -rf $W/reqdef; git clone -q -b fx/wm-min-reqdef https://github.com/sankalphs/lci-difftest $W/reqdef && cd $W/reqdef || exit 1
          lci plan --json --event workflow_dispatch | python3 -c "import json,sys;d=json.load(sys.stdin);print('reqdef', d.get('ok'), (d.get('error') or {}).get('message'))"
          lci plan --json --event workflow_dispatch --workflow ctl.yml | python3 -c "import json,sys;d=json.load(sys.stdin);print('ctl', d.get('ok'))"
          cd $W || exit 1 ;;
  esac
done
echo SEQ-END
