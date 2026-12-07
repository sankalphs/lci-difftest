#!/bin/sh
# YI: lci plan/run for closed PRs in a fresh clone of the head branch, with no pre-fetch of pull refs.
# Usage: sh findings/yi_nofetch.sh <workdir> ["<fixture> <pr>"...]   (Windows Git Bash or WSL)
W="$1"; shift
CASES="$*"; [ -z "$CASES" ] && set -- "yi-close 27" "yi-merge 26"
D=${D:-/d/Coding/lci-difftest}
URL=https://github.com/sankalphs/lci-difftest.git
for case in "$@"; do
  name=${case% *}; n=${case#* }
  rm -rf "$W/$name"
  git -c http.postBuffer=1048576 clone -q --branch "fx/$name" "$URL" "$W/$name"
  cd "$W/$name" || exit 1
  echo "== $name PR $n: head=$(git rev-parse HEAD)"
  echo "-- lci plan --pr $n"
  lci plan --json --pr "$n" | python -c "import json,sys;d=json.load(sys.stdin);e=d.get('error');r=d.get('result') or {};print('error',e and (e['code'],e['message'],e.get('hint')));rp=r.get('replay');print('replay',rp and json.dumps(rp)[:400])"
  echo "-- lci run --pr $n --isolate"
  lci run --json --no-cache --os-policy strict --pr "$n" --isolate | python -c "import json,sys;d=json.load(sys.stdin);e=d.get('error');r=d.get('result') or {};print('ok',d.get('ok'),'error',e and (e['code'],e['message'],e.get('hint')));print([(j['key'],j.get('status')) for j in r.get('jobs',[])])"
  echo "-- lci run --event-file closed --isolate"
  lci run --json --no-cache --os-policy strict --event-file "$D/fixtures/$name/closed.event.json" --isolate | python -c "import json,sys;d=json.load(sys.stdin);e=d.get('error');r=d.get('result') or {};print('ok',d.get('ok'),'error',e and (e['code'],e['message'],e.get('hint')));print([(j['key'],j.get('status')) for j in r.get('jobs',[])])"
  echo "-- git ls-remote refs/pull/$n/*"
  git ls-remote origin "refs/pull/$n/*"
  M=$(python -c "import json,sys;print(json.load(open(sys.argv[1]))['pull_request']['merge_commit_sha'])" "$D/fixtures/$name/closed.event.json")
  echo "-- git fetch origin $M (the merge commit by SHA)"
  git -c http.postBuffer=1048576 fetch -q origin "$M" && echo "fetch-sha-ok $(git cat-file -t "$M")"
  cd "$W"
done
