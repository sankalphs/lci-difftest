#!/bin/bash
# NU: run fixtures with the old build in fresh copies: nu_old.sh <fx>...
. /path/to/lci-difftest/findings/nu_env.sh
LCI=${LCI:-/path/to/work
mkdir -p $NUS/old
for fx in "$@"; do
  d=$NUS/old/$fx-$(date +%s%N); mkdir $d; cp -r /path/to/lci-difftest/fixtures/$fx/. $d/
  cd $d; git init -q -b main .; git config user.email nu@example.com; git config user.name nu; git config commit.gpgsign false; git add -A; git commit -qm x
  git remote add origin https://github.com/sankalphs/lci-difftest.git
  env -u GH_TOKEN -u GITHUB_TOKEN HOME=$NUS/home timeout 420 $LCI run --json --no-cache --parallel 4 > $NUS/old/$fx.json 2>$NUS/old/$fx.err
  python3 - $fx <<'P'
import json,sys,glob
r=json.load(open('/path/to/work'%sys.argv[1]))
print('##',sys.argv[1],r.get('lci_version') or r.get('version'),json.dumps(r.get('error'))[:200])
if not r.get('result'): sys.exit()
d=json.load(open(r['result']['log_dir']+'/result.json')); print('gaps',d.get('gaps'))
import subprocess
for j in d['jobs']:
    print(j['key'],j.get('status'),[(l.get('status'),l.get('reason')) for l in j.get('legs') or []])
for f in sorted(glob.glob(r['result']['log_dir']+'/**/*.log',recursive=True)):
    for x in open(f,errors='replace'):
        if 'DIFF::' in x and 'echo' not in x: print('  ',f.split('/')[-1],x[x.find('DIFF::'):].strip()[:150])
P
done
