#!/bin/bash
# QB: rebuild the pre-push states of F1 (second remote), F2 (single-branch clone), F3 (stale ref) in WSL and plan.
set -u
LCI=~/.local/bin/lci
W=~/qb-work
URL=https://github.com/sankalphs/lci-difftest
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
rm -rf "$W"; mkdir -p "$W"; cd "$W" || exit 1
summ() { python3 -c '
import json,sys
d=json.load(open(sys.argv[1])); r=d["result"]; g=r["git"]
print("RUN:", ",".join(sorted(w["name"] for w in r["workflows"] if w["status"]=="run")))
print("diff_base:", g.get("diff_base"), "changed:", g.get("changed_files"), "upstream:", g.get("upstream"))' "$1"; }

echo "== F1 second remote"
git init -q -b main f1 && cd f1 || exit 1
git remote add origin "$URL"
git config --replace-all remote.origin.fetch '+refs/heads/fx/qb-*:refs/remotes/origin/fx/qb-*'
git fetch -q origin
git init -q --bare ../alice.git; git remote add alice ../alice.git
git push -q alice 8d497fa3a46a90bacfd7a4bcb742ff4f2a4d66c7:refs/heads/feat; git fetch -q alice
git update-ref -d refs/remotes/origin/fx/qb-fork1
git checkout -q -b fx/qb-fork1 59058fc19122754da43e099679223f95e28caa51
$LCI plan --json > ../f1.json; summ ../f1.json
cd "$W"

echo "== F2 single-branch clone, second push"
git clone -q -c core.autocrlf=false --single-branch -b fx/qb-base "$URL" f2 && cd f2 || exit 1
git fetch -q origin fx/qb-sb2:fx/qb-sb2
git checkout -q fx/qb-sb2
git config branch.fx/qb-sb2.remote origin; git config branch.fx/qb-sb2.merge refs/heads/fx/qb-sb2
git reset -q --hard 0db53d8c04d9a6d2afa5f0e967c33b4f38dc4adc
$LCI plan --json > ../f2.json; summ ../f2.json
cd "$W"

echo "== F3 stale ref of a branch deleted on the server"
git init -q -b main f3 && cd f3 || exit 1
git remote add origin "$URL"
git config --replace-all remote.origin.fetch '+refs/heads/fx/qb-*:refs/remotes/origin/fx/qb-*'
git fetch -q origin
git update-ref refs/remotes/origin/fx/qb-del1 edcf3ea57773283964216281669d6695455544ac
git update-ref -d refs/remotes/origin/fx/qb-del2
git checkout -q -b fx/qb-del2 23919e12b1cbba5e4b97d372bdece5566b0acc32
$LCI plan --json > ../f3.json; summ ../f3.json
echo "-- after git fetch --prune"
git fetch -q --prune origin; git update-ref -d refs/remotes/origin/fx/qb-del2
$LCI plan --json > ../f3p.json; summ ../f3p.json

echo "== F-ren: 1600 renames + zz/t.txt (ff push 91d0d9d -> 1ec553f)"
LCI=~/.local/bin/lci; W=~/qb-work; URL=https://github.com/sankalphs/lci-difftest
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
cd "$W" || exit 1; rm -rf fr; git init -q -b main fr && cd fr || exit 1
git remote add origin "$URL"
git config --replace-all remote.origin.fetch '+refs/heads/fx/qb-*:refs/remotes/origin/fx/qb-*'
git fetch -q origin
git checkout -q -b fx/qb-ren 1ec553fb272a4fd945e8d2cea272e27e164f26dc
git update-ref refs/remotes/origin/fx/qb-ren 91d0d9d09b733ae171c0a7136fa0a5e4c468469c
git branch -q -u origin/fx/qb-ren
$LCI plan --json > ../fr.json
python3 -c '
import json,sys
d=json.load(open(sys.argv[1])); r=d["result"]; g=r["git"]
print("RUN:", ",".join(sorted(w["name"] for w in r["workflows"] if w["status"]=="run")), "diff_base:", g.get("diff_base"), "changed:", g.get("changed_files"))' ../fr.json
