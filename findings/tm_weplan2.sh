#!/bin/bash
# TM: details of lci plan at the [skip ci] head of fx/we-sk (clone made by we_plan.sh in $W). Usage: tm_weplan2.sh <W> <lci>
W="$1"; L="$2"
cd "$W" || exit 1
git checkout -q -f -B fx/we-sk 3c1bdc1007c76a5287a12dec4694467db28b77b2
git update-ref refs/remotes/origin/fx/we-sk 3c1bdc1007c76a5287a12dec4694467db28b77b2^1
"$L" version | head -1
"$L" plan --json | python3 -c "
import json,sys
d=json.load(sys.stdin); r=d.get('result') or {}
for w in r.get('workflows', []): print({k: v for k, v in w.items() if k not in ('jobs',)})
for j in (r.get('jobs') or [])[:3]: print({k: j.get(k) for k in ('key', 'status', 'reason')})
print('notes', [n for n in (r.get('notes') or [])][:3])
" 2>&1 | cut -c1-400
# control: the plain parent commit
git checkout -q -f -B fx/we-sk e2a5861bba
git update-ref refs/remotes/origin/fx/we-sk e2a5861bba^1
"$L" plan --json | python3 -c "
import json,sys
d=json.load(sys.stdin); r=d.get('result') or {}
print('control', [(w.get('filter'), w.get('status'), w.get('reason')) for w in r.get('workflows', [])])
" 2>&1 | cut -c1-400
# tag at the [skip ci] commit (local tag; the remote we-sk-t1 tag is gone)
git checkout -q -f --detach 3c1bdc1007c76a5287a12dec4694467db28b77b2
git tag -f tm-sk-t1 HEAD >/dev/null
"$L" plan --json --tag tm-sk-t1 | python3 -c "
import json,sys
d=json.load(sys.stdin); r=d.get('result') or {}
print('tag_skip', d.get('ok'), [(w.get('filter'), w.get('status'), w.get('reason')) for w in r.get('workflows', [])], (d.get('error') or {}).get('message'))
" 2>&1 | cut -c1-400
git tag -d tm-sk-t1 >/dev/null
