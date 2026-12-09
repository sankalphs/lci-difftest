#!/usr/bin/env bash
# TQ: #210 in WSL: a clone of fx/xe-min-noexec on a Windows drive (/mnt/c), run with the main build (and the base 5b2d0a9).
# Usage (WSL): bash findings/tq_xe.sh <mnt-work-dir> [main|base]
set -u
W=$1; WHO=${2:-main}
export PATH=/tmp/tq-bin:$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
# If /tmp/tq-bin/lci is missing, set TQ_LCI_LINUX to the /mnt/c path of %TEMP%/tq-bin/lci-linux.
[ -x /tmp/tq-bin/lci ] || { mkdir -p /tmp/tq-bin && cp "${TQ_LCI_LINUX:?set TQ_LCI_LINUX}" /tmp/tq-bin/lci && chmod +x /tmp/tq-bin/lci; }
if [ "$WHO" = main ]; then L=/tmp/tq-bin/lci; S=/var/tmp/tq-state; else L=$HOME/.local/bin/lci; S=/var/tmp/tq-state-base; fi
export LCI_STATE_DIR=$S/state LCI_ACTIONS_DIR=$S/actions LCI_TOOL_CACHE=$S/tools
mkdir -p "$LCI_STATE_DIR" "$LCI_ACTIONS_DIR" "$LCI_TOOL_CACHE" "$W"
"$L" version
cd "$W" || exit 1
rm -rf noexec-$WHO
git clone -q -b fx/xe-min-noexec https://github.com/sankalphs/lci-difftest.git noexec-$WHO || exit 1
cd noexec-$WHO || exit 1
echo "filemode=$(git config core.filemode) mode=$(git ls-files -s build.sh | cut -c1-6)"
"$L" run --json --os-policy strict --no-cache --parallel 1 > ../tq-xe-$WHO.json; echo "exit=$?"
python3 - "../tq-xe-$WHO.json" <<'EOF'
import json, os, sys
d = json.load(open(sys.argv[1])); r = d.get('result') or {}
e = d.get('error'); print('ok', d.get('ok'), 'error', e and (e.get('code'), e.get('message', '')[:200]))
print('workspace', r.get('workspace'))
for w in (d.get('warnings') or []) + (r.get('warnings') or []): print('warn', str(w)[:300])
rj = os.path.join(r.get('log_dir') or '', 'result.json')
f = json.load(open(rj)) if os.path.exists(rj) else r
for j in f.get('jobs', []):
    for l in j.get('legs') or []:
        print('leg', j['key'], l.get('name'), l.get('status'), l.get('reason'), l.get('exit_code'),
              [(s.get('name'), s.get('status'), s.get('exit_code')) for s in l.get('steps') or []])
EOF
cd .. && rm -rf noexec-$WHO
