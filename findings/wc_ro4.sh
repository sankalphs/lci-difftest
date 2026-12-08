#!/usr/bin/env bash
# wc_ro4.sh: run wc-ro 4 times (--isolate) in one WSL session; list slot state after each run.
export PATH=$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export DIFFTEST_WORK=$HOME/difftest-work
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
R=/mnt/d/Coding/lci-difftest
fx=wc-ro
meta=$R/out/$fx/meta.json
branch=$(python3 -c "import json;print(json.load(open('$meta'))['branch'])")
sha=$(python3 -c "import json;print(json.load(open('$meta'))['sha'])")
cd ~
key=""
for i in 1 2 3 4; do
  python3 $R/harness/local.py https://github.com/sankalphs/lci-difftest.git "$branch" "$sha" $R/out/$fx/linux.r$i.json --isolate --parallel 1
  python3 -c "
import json;d=json.load(open('$R/out/$fx/linux.r$i.json'));j=d['jobs']['ro.yml/build (ubuntu-latest)']
print('run $i', j['conclusion'], [s[1] for s in j['steps']], j['markers'].get('before_build_rodir_f_txt'))"
  echo "uptime $(cut -d' ' -f1 /proc/uptime)"
  for s in /tmp/lci-slots/*/; do
    [ -e "$s/w/fx_$fx-${sha:0:8}" ] || [ -e "$s/prev" ] || continue
    if grep -rqs "" "$s/w/fx_$fx-${sha:0:8}/.github/workflows/ro.yml" "$s/prev/.github/workflows/ro.yml"; then
      echo "slot $s: $(ls -A $s | tr '\n' ' ') | w: $(ls -A $s/w/*/ 2>/dev/null | tr '\n' ' ') | prev: $(ls -A $s/prev 2>/dev/null | tr '\n' ' ')"
    fi
  done
  echo "fresh: $(ls -d /tmp/lci-ws-* 2>/dev/null | tr '\n' ' ')"
  (cd "$DIFFTEST_WORK/fx_$fx-${sha:0:8}" && lci logs ro.yml/build --leg 0 --step 1 --tail 0 2>&1 | grep -iE "reuse|error|clean" | head -3)
done
