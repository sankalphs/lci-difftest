#!/usr/bin/env bash
# TO: #379 (a remote action repository that is gone runs from the saved ref) with a local file:// action server.
# Usage: bash findings/to_delrepo.sh <lci> <scratch-dir>   (Git Bash on Windows or WSL bash; dir outside any work tree)
set -u
LCI=$1; B=$2
PY=python3; case "$(uname -s)" in MINGW*|MSYS*) PY=python;; esac
rm -rf "$B"; mkdir -p "$B" && cd "$B" || exit 1
G="git -c user.name=x -c user.email=x@example.invalid"
git init -q -b main src && cd src || exit 1
printf 'name: act\nruns:\n  using: composite\n  steps:\n    - run: echo DIFF::act=ran\n      shell: bash\n' > action.yml
$G add -A && $G commit -qm a && git tag v1 && cd .. || exit 1
mkdir -p srv/own && git clone -q --bare src srv/own/act
case "$(uname -s)" in MINGW*|MSYS*) SRV="file:///$(cd srv && pwd -W)";; *) SRV="file://$B/srv";; esac
export LCI_ACTIONS_URL="$SRV" LCI_ACTIONS_DIR="$B/actions" LCI_STATE_DIR="$B/state"
git init -q -b main r && cd r || exit 1
mkdir -p .github/workflows
printf 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: own/act@v1\n' > .github/workflows/ci.yml
printf 'remote_actions: true\n' > .lci.yml
$G add -A && $G commit -qm w
show() { $PY -c '
import json, sys
d = json.load(sys.stdin); r = d.get("result") or {}; e = d.get("error") or {}
print("  ok", d.get("ok"), "code", e.get("code"), (e.get("message") or "")[:200])
print("  remote", json.dumps(r.get("remote") or r.get("actions_cache") or "")[:300])
print("  gaps", [(g.get("id"), g.get("reason")) for g in r.get("gaps") or []])
print("  jobs", [(j.get("key") or j.get("name"), j.get("status"), j.get("reason", "")) for j in r.get("jobs") or []])
print("  failures", [str(f.get("error") or f.get("tail") or "")[:200] for f in r.get("failures") or []])
print("  warnings", [w[:200] for w in r.get("warnings") or []])
'; }
echo "== run 1 (repository present)"; "$LCI" run --json --os-policy all --no-cache --parallel 1 | show
rm -rf "$B/srv/own/act"
echo "== run 2 (repository deleted)"; "$LCI" run --json --os-policy all --no-cache --parallel 1 | show
cd / && rm -rf "$B"
