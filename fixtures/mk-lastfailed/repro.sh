#!/bin/bash
# repro.sh <new folder> [lci args]: run lci on an older commit (test_total fails), then on the commit of the fixture.
set -e
src=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cp -r "$src/." "$1"; cd "$1"; shift
git init -qb main; git config user.name t; git config user.email t@example.invalid
sed -i 's/sum(q \* p/sum(p + p/; /        with lock:  /d; s/^            return len/        return len/' orders.py
git add -A; git commit -qm 'old: total is wrong'
lci run --json --no-cache "$@" > /dev/null || echo "old commit: exit $?"
cp "$src/orders.py" .; git commit -qam 'total is right, sync hangs'
lci run --json --no-cache "$@" | python3 -c "
import json,sys
d=json.load(sys.stdin); print('ok', d['ok'])
for j in d['result']['jobs']: print(j['id'], j['status'])
print('warnings', d['result']['warnings'])"
