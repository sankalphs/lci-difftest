#!/bin/bash
# nu_check.sh <fixture>: load check with lci plan in a private copy
set -e
S=/path/to/work; W=$S/chk/$1-$(date +%s%N)
cp -r "/path/to/lci-difftest/fixtures/$1" "$W"; cd "$W"
git init -q -b "fx/$1" . && git remote add origin https://github.com/sankalphs/lci-difftest.git && git add -A && git -c user.name=d -c user.email=d@example.invalid commit -qm x
env -i PATH="$PATH" HOME=$S/home TMPDIR=$S/tmp timeout 60 lci plan --json > "$S/plan.json" || true
python3 - "$S/plan.json" <<'P'
import json,sys
d=json.load(open(sys.argv[1]))
print(json.dumps(d.get('error'))[:3000]); r=d.get('result') or {}
print({k:(len(v) if isinstance(v,(list,dict)) else v) for k,v in r.items()})
for g in r.get('gaps') or []: print('gap',json.dumps(g)[:250])
P
