#!/usr/bin/env bash
# TQ: #177 with a local stand-in for GitHub's PR refs (PR 21 of lci-difftest is closed; refs/pull/21/merge is gone).
# A bare repo holds the real commits (fetched by SHA from GitHub) as fx/zo-min-payload-base (A), fx/zo-min-payload (H2),
# refs/pull/21/head and refs/pull/21/merge. The work clone's origin URL stays the GitHub URL; fetches go to the bare
# repo through url.<bare>.insteadOf (repo-local config only).
# Usage: findings/tq_zo.sh <lci> <scratch-dir> sync|opened
set -u
LCI=$1; W=$2; CASE=$3
ROOT=$(cd "$(dirname "$0")/.." && pwd)
URL=https://github.com/sankalphs/lci-difftest.git
A=7ae1c5f2697346689cc7186fec7038e562b878d0; H1=8e7ebe239f3c40c5d604d4f68cabf3974abdbc83; H2=9f2c763596ed3d9e1c98da8be478f669e23ee212
M1=ac3247807cea52c3596e00fd78c6fb8cc9c2bd85; M2=111e65a79132a1b8cead2e0d0ce3b16812434edf
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
mkdir -p "$W"; cd "$W" || exit 1
if [ ! -d objs.git ]; then
  git init -q --bare objs.git && git -C objs.git fetch -q "$URL" $A $H1 $H2 $M1 $M2 || exit 1
fi
if [ "$CASE" = sync ]; then HEADC=$H2; MERGE=$M2; PAY=payload-synchronize.json; else HEADC=$H1; MERGE=$M1; PAY=payload-opened.json; fi
rm -rf bare-$CASE.git work-$CASE
git clone -q --bare objs.git bare-$CASE.git
git -C bare-$CASE.git update-ref refs/heads/fx/zo-min-payload-base $A
git -C bare-$CASE.git update-ref refs/heads/fx/zo-min-payload $HEADC
git -C bare-$CASE.git update-ref refs/pull/21/head $HEADC
git -C bare-$CASE.git update-ref refs/pull/21/merge $MERGE
B="file://$(cd bare-$CASE.git && pwd -W 2>/dev/null || pwd)"
git -c "url.$B.insteadOf=$URL" clone -q --branch fx/zo-min-payload "$URL" work-$CASE || exit 1
cd work-$CASE || exit 1
git config "url.$B.insteadOf" "$URL"
git fetch -q origin refs/pull/21/merge refs/pull/21/head
git -c advice.detachedHead=false checkout -q --detach $MERGE
echo "case=$CASE HEAD=$(git rev-parse --short HEAD) payload=$PAY merge_commit_sha(payload)=$(python -c "import json,sys;print(json.load(open(sys.argv[1]))['pull_request']['merge_commit_sha'])" "$ROOT/out/zo-min-payload/$PAY")"
"$LCI" run --json --os-policy all --no-cache --parallel 1 --event-file "$ROOT/out/zo-min-payload/$PAY" > ../tq-zo-$CASE.json; echo "exit=$?"
python - "../tq-zo-$CASE.json" <<'EOF'
import json, os, re, sys
d = json.load(open(sys.argv[1], encoding='utf-8')); r = d.get('result') or {}
e = d.get('error'); print('ok', d.get('ok'), 'error', e and (e.get('code'), (e.get('message') or '')[:300], (e.get('hint') or '')[:200]))
print('sha', r.get('sha'), 'event', r.get('event'))
rj = os.path.join(r.get('log_dir') or '', 'result.json')
f = json.load(open(rj, encoding='utf-8')) if os.path.exists(rj) else r
M = re.compile(r'DIFF::([A-Za-z0-9_.-]+)=(.*?)\s*$', re.M)
for j in f.get('jobs', []):
    for l in j.get('legs') or []:
        mk = {}
        for s in l.get('steps') or []:
            p = os.path.join(r.get('log_dir') or '', s.get('log') or '')
            if s.get('log') and os.path.isfile(p):
                mk.update(M.findall(open(p, encoding='utf-8', errors='replace').read()))
        print('leg', j['key'], l.get('name'), l.get('status'), l.get('reason'), mk)
EOF
