#!/usr/bin/env bash
# lci push -- origin <branch>:<branch> where <branch> == HEAD when lci checks it,
# then <branch> moves to an untested child commit T (state.txt = bad) while the workflows run.
# HEAD and the work tree do not change. Usage: xg_moveref.sh <branch> [delay]
set -u
PY=${PY:-python3}
B=$1; D=${2:-6}
S=$(git rev-parse HEAD)
git branch -f "$B" "$S"
blob=$(printf 'bad\n' | git hash-object -w --stdin)
idx=$(mktemp); rm -f "$idx"
GIT_INDEX_FILE=$idx git read-tree "$S"
GIT_INDEX_FILE=$idx git update-index --cacheinfo "100644,$blob,state.txt"
tree=$(GIT_INDEX_FILE=$idx git write-tree); rm -f "$idx"
T=$(git commit-tree "$tree" -p "$S" -m "xg: untested child T, state bad")
echo "S=$S T=$T state.txt in T: $(git show "$T:state.txt")"
( sleep "$D"; git update-ref "refs/heads/$B" "$T"; echo "moved $B to T at $(date +%T)" ) &
lci push --json -- origin "$B:refs/heads/$B" > ../moveref.json
echo "lci exit=$?"
wait
$PY - <<'EOF'
import json
d=json.load(open('../moveref.json')); r=d.get('result') or {}
print('error:', d.get('error'))
print('run sha:', r.get('run',{}).get('sha'), 'ok:', r.get('run',{}).get('ok'))
print('push:', r.get('push') and r['push']['args'])
p=r.get('post')
print('post:', p and (p['sha'], [(s['context'],s['state'],s['description'],s['action']) for s in p['statuses']]))
EOF
git ls-remote origin "refs/heads/$B"
