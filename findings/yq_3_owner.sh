#!/bin/bash
# YQ finding 2: git refuses the repository (safe.directory / "dubious ownership"): lci runs it as a
# non-git folder (sha "", branch "", branch-filtered workflows skipped), --isolate says
# "not a git repository", lci status says "git init and commit". git's own message is never shown.
# GIT_TEST_ASSUME_DIFFERENT_OWNER=1 makes git behave as for a repository of another user (UNC share,
# external disk, a clone made by another account). Windows: same with a \\localhost\C$\... cwd.
# Usage (WSL/Linux): bash findings/yq_3_owner.sh
set -u
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
base="$HOME/yq-owner"
rm -rf "$base"; mkdir -p "$base"
git -c http.postBuffer=1048576 clone -q --branch fx/yq-min-owner https://github.com/sankalphs/lci-difftest.git "$base/r"
git -C "$base/r" branch --unset-upstream 2>/dev/null
git -C "$base/r" update-ref -d refs/remotes/origin/fx/yq-min-owner
cd "$base/r" || exit 1
show() {
  python3 -c '
import json, os, sys
d = json.load(sys.stdin)
r = d.get("result") or {}
print("  ok", d.get("ok"), "error", json.dumps(d.get("error"))[:300])
if "git" in r: print("  git", json.dumps(r["git"]))
ld = r.get("log_dir")
if ld and os.path.isdir(ld):
    for root, _, fs in os.walk(ld):
        for f in fs:
            if f.endswith(".log"):
                for line in open(os.path.join(root, f), errors="replace"):
                    if line.startswith("DIFF::") or "error" in line: print("   ", os.path.relpath(os.path.join(root, f), ld), line.rstrip())
for j in r.get("jobs", []): print("  job", j.get("key"), j.get("status"), j.get("reason", ""))
'
}
for mode in normal owner; do
  if [ $mode = owner ]; then export GIT_TEST_ASSUME_DIFFERENT_OWNER=1; fi
  echo "=== $mode: git rev-parse HEAD"; git rev-parse HEAD 2>&1 | head -2
  echo "=== $mode: lci plan"; lci plan --json | show
  echo "=== $mode: lci run"; lci run --json --os-policy strict --no-cache | show
  echo "=== $mode: lci run --isolate"; lci run --json --os-policy strict --no-cache --isolate | show
  echo "=== $mode: lci status"; lci status --json | show
done
