#!/bin/bash
# Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/.github" "$here/BROKEN" .; git remote add origin https://github.com/example/x.git
git add -A; git commit -qm "fixture ü"
run() { rc=0; timeout 100 lci run --json --no-cache > ../log 2>/dev/null || rc=$?; python3 -c "
import json; r = json.load(open('../log'))['result']; print('$1:', 'exit $rc', [(j['key'], j['status']) for j in r['jobs']], r.get('warnings'))"; }
run 'default'                                         # release fails, as on GitHub
git config --global i18n.logOutputEncoding ISO-8859-1; run 'i18n.logOutputEncoding=ISO-8859-1'   # release skipped, exit 0
git config --global --unset i18n.logOutputEncoding; git config --global i18n.commitEncoding GBK; run 'i18n.commitEncoding=GBK'
