#!/bin/bash
# TR batch 3: remaining fixtures, dispatch pseudo-cases, xk job-graph, xm filter plans, #271 tag repro. One lci run at a time.
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
free() { powershell.exe -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'; }
echo "free MB: $(free)"
python findings/tr_tool.py both xu-min-lfs-iso xu-min-wflink xu-min-wfcase xt-min-node-pm-subdir xv-min-concgroup xv-min-runname \
  xv-min-litexpr xv-min-permexpr xv-min-concqueue xv-min-envlen xw-min-compcoe xw-min-iferr xw-min-comppost
# extra cases from issue comments: #239 xs-min-winfold (Windows), #243 va-min-sumread wd-min-pathdir, #293 yw-coe2,
# #254 yy-min-pwshshim vt-min-bashargv, #248 yg-inputs2, #233 ys-life2, #244 ww-cmds2
# second minimal fixtures named in the bodies
python findings/tr_tool.py both xj-min-late2 xj-min-late3 xo-min-dlposix2 xo-min-dlposix28 xo-min-dlposix8 xs-min-dots \
  xr-min-typedkeys xw-min-iferrjob xp-min-callname
python findings/tr_tool.py win xs-min-winfold yy-min-pwshshim
python findings/tr_tool.py both va-min-sumread wd-min-pathdir yw-coe2 vt-min-bashargv yg-inputs2 ys-life2 ww-cmds2
# dispatch pseudo-cases (#260, #261)
for pc in "xp-min-dispdef--dd2-def xp-dispdef.yml" "xp-min-dispdef--dd2-c-1p0 xp-dispdef.yml" \
          "xp-min-callin--ci-def xp-ci.yml" "xp-min-callin--ci-given xp-ci.yml"; do
  set -- $pc
  echo "free MB: $(free)"
  python findings/tr_tool.py win "$1" -- --event workflow_dispatch --workflow "$2" --inputs "@D:/Coding/lci-difftest/out/$1/inputs.json"
  python findings/tr_tool.py wsl "$1" -- --event workflow_dispatch --workflow "$2" --inputs "@/mnt/d/Coding/lci-difftest/out/$1/inputs.json"
done
# xk job graphs (#245 --parallel 1, #246 --parallel 2)
echo "free MB: $(free)"
python findings/tr_xk.py local xk-min-callanc windows all
python findings/tr_xk.py wsl xk-min-callanc all
TR_PARALLEL=2 python findings/tr_xk.py local xk-min-earlyskip windows all
TR_PARALLEL=2 python findings/tr_xk.py wsl xk-min-earlyskip all
# #247 action.yml parts (xl_tool layout, policy host)
TR_MOD=xl_tool python findings/tr_xk.py local xl-min-emptykey2 windows host
TR_MOD=xl_tool python findings/tr_xk.py wsl xl-min-emptykey2 host
# xm filter plans (#255-#259)
echo "free MB: $(free)"
python findings/tr_xm.py win xm-min-ds xm-min-null xm-min-pat xm-min-many
python findings/tr_xm.py wsl xm-min-ds xm-min-null xm-min-pat xm-min-many
# #271 tag payload (local only)
echo "free MB: $(free)"
echo "=== tag windows"
LCI_STATE_DIR="$TEMP/tr-state/state" LCI_TOOL_CACHE="$TEMP/tr-state/tools" LCI_ACTIONS_DIR="$TEMP/tr-state/actions" \
  bash findings/tr_tag.sh "$TEMP/tr-tag" "$TEMP/tr-bin/lci.exe" --os-policy all
echo "=== tag wsl"
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-26.04 bash /mnt/d/Coding/lci-difftest/findings/tr_tag_wsl.sh
# #272 github.token in missing_secrets (branch deleted: local scratch repo)
echo "=== token windows"
bash findings/tr_local.sh "$TEMP/tr-bin/lci.exe" "$TEMP/tr-state" "$PWD/fixtures/xq-min-token" "$TEMP/tr-scratch/token" "$PWD/out/tr-main/xq-min-token/local-win.json"
echo "=== token wsl"
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-26.04 bash -c 'cd /tmp && export PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin && bash /mnt/d/Coding/lci-difftest/findings/tr_local.sh /tmp/tr-bin/lci /var/tmp/tr-state /mnt/d/Coding/lci-difftest/fixtures/xq-min-token /tmp/tr-scratch/token /mnt/d/Coding/lci-difftest/out/tr-main/xq-min-token/local-wsl.json'
echo SEQ DONE
