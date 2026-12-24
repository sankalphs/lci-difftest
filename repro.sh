#!/bin/bash
# The developer has an ignored .env and an ignored prisma/dev.db with one note. Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/." .; rm repro.sh; git add -A; git commit -qm x
git remote add origin https://github.com/example/x.git
echo 'DATABASE_URL="file:./dev.db"' > .env
py() { python3 -c "import sqlite3,sys; c = sqlite3.connect('prisma/dev.db'); r = c.execute(sys.argv[1]).fetchall(); c.commit(); print('  notes in dev.db:', *r[0]) if r else None" "$1"; }
py 'CREATE TABLE "Note" ("id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT, "text" TEXT NOT NULL)'; py "insert into Note (text) values ('work of a week')"
run() { rc=0; timeout 110 lci run --json --no-cache "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']])"; }
py 'select count(*) from Note'; run --isolate; py 'select count(*) from Note'
run --job reset; py 'select count(*) from Note'
run --job status
