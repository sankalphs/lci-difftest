#!/bin/bash
# TR: #288 dangling workflow symlink. Reuses the wflink scratch repo from tr_xu.sh. Usage: tr_dangle.sh <scratch> <lci>
set -u
W=$1; LCI=$2
cd "$W" || exit 1
export GIT_AUTHOR_NAME=tr GIT_AUTHOR_EMAIL=tr@example.invalid GIT_COMMITTER_NAME=tr GIT_COMMITTER_EMAIL=tr@example.invalid
rm -f .github/workflows/link.yml && ln -s ../../wf/missing.yml .github/workflows/link.yml || exit 1
git add -A && git commit -qm "dangling" || exit 1
"$LCI" run --json --no-cache --parallel 1 --os-policy strict 2>/dev/null > "$W.json"
python3 -c "
import json,sys; j=json.load(open(sys.argv[1]))
e=j.get('error') or {}; r=j.get('result') or {}
print('ok',j.get('ok'),e.get('code',''),e.get('message','')[:200])
for k in ('invalid_workflows','workflow_errors','errors'):
    if r.get(k): print(k, json.dumps(r[k])[:400])
for jb in r.get('jobs',[]): print('job',jb.get('key') or jb.get('id'),jb.get('status'))
" "$W.json"
rm -f "$W.json"
