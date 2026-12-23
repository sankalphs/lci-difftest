#!/bin/bash
# lci watch: run 1 at the start, then an edit that breaks good.yml. Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/.github" .; git remote add origin https://github.com/example/x.git
echo 1 > v; git add -A; git commit -qm 1; git update-ref refs/remotes/origin/main HEAD
timeout 30 lci watch --json --interval 100 --max-runs 2 > ../watch 2>/dev/null & w=$!
for i in $(seq 100); do grep -q '"watch.run"' ../watch && break; sleep .1; done; sleep .3
cp "$here/v" v; wait $w || true
python3 - <<'P'
import json
for l in open('../watch'):
    e = json.loads(l)
    if e.get('event') in ('watch.run', 'watch.change'): print(e['event'], {k: e.get(k) for k in ('run', 'run_id', 'jobs', 'jobs_failed', 'all', 'workflows') if k in e}, (e.get('error') or {}).get('message', ''), [f['job'] for f in e.get('failures', [])])
P
rc=0; timeout 30 lci run --json --no-cache > ../run 2>/dev/null || rc=$?
python3 -c "import json; r = json.load(open('../run'))['result']; print('lci run', $rc, [(j['key'], j['status']) for j in r['jobs']], [f['job'] for f in r['failures']])"
