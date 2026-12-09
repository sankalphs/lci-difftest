#!/usr/bin/env bash
# TO: closed pull request replays #342 #343 #344 with the lci MAIN build (LCI, LCI_STATE_DIR, ... set by the caller).
# Usage: bash findings/to_yi.sh <scratch-dir> [pr]   ("pr" also runs the --pr cases: Windows only, needs gh)
set -u
BASE=$1; MODE=${2:-}
FX=/d/Coding/lci-difftest/fixtures; [ -d "$FX" ] || FX=/mnt/d/Coding/lci-difftest/fixtures
PY=python3; command -v python3 >/dev/null 2>&1 && python3 -c 1 2>/dev/null || PY=python
case "$(uname -s)" in MINGW*|MSYS*) PY=python;; esac
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
"$LCI" version
clone() { rm -rf "$2"; git clone -q --branch "$1" https://github.com/sankalphs/lci-difftest.git "$2"; }
show() {  # <out.json>
  $PY -c '
import json, os, sys, glob
d = json.load(open(sys.argv[1], encoding="utf-8"))
r = d.get("result") or {}
e = d.get("error") or {}
print("  ok", d.get("ok"), "code", e.get("code"), (e.get("message") or "")[:200], "hint", (e.get("hint") or "")[:160])
rp = r.get("replay") or {}
if rp: print("  replay", json.dumps(rp)[:300])
for j in r.get("jobs", []): print("  job", j.get("key") or j.get("name"), j.get("status"), j.get("reason", ""))
print("  warnings", [w[:200] for w in r.get("warnings") or []])
ld = r.get("log_dir")
if ld:
    for f in glob.glob(os.path.join(ld, "**", "*.log"), recursive=True):
        for line in open(f, encoding="utf-8", errors="replace"):
            if line.startswith("DIFF::"): print("   ", line.rstrip())
' "$1"
}
mkdir -p "$BASE"
echo "##### #342 merged closed payload, --isolate --event-file"
clone fx/yi-min-merged "$BASE/m"; cd "$BASE/m" || exit 1
"$LCI" run --json --no-cache --isolate --parallel 1 --os-policy host --event-file "$FX/yi-min-merged/closed.event.json" > "$BASE/342.json"; show "$BASE/342.json"
echo "##### #343 unmerged closed payload, fresh clone, --event-file (no manual fetch)"
clone fx/yi-min-unmerged "$BASE/u"; cd "$BASE/u" || exit 1
git checkout -q --detach origin/fx/yi-min-unmerged
"$LCI" run --json --no-cache --parallel 1 --os-policy host --event-file "$FX/yi-min-unmerged/closed.event.json" > "$BASE/343ef.json"; show "$BASE/343ef.json"
if [ "$MODE" = pr ]; then
  echo "##### #343 lci plan --pr 30 / run --pr 30 --isolate (fresh clone)"
  clone fx/yi-min-unmerged "$BASE/u2"; cd "$BASE/u2" || exit 1
  "$LCI" plan --json --pr 30 > "$BASE/343plan.json"; show "$BASE/343plan.json"
  "$LCI" run --json --no-cache --parallel 1 --os-policy host --pr 30 --isolate > "$BASE/343pr.json"; show "$BASE/343pr.json"
  echo "##### #344 merged PR 29: lci run --pr 29 at the head sha"
  clone fx/yi-min-merged "$BASE/m2"; cd "$BASE/m2" || exit 1
  git checkout -q --detach e1fdb5b856e3ff366262771087110b24b79a2e60
  "$LCI" run --json --no-cache --parallel 1 --os-policy host --pr 29 > "$BASE/344.json"; show "$BASE/344.json"
fi
cd / && rm -rf "$BASE/m" "$BASE/u" "$BASE/u2" "$BASE/m2"
echo "##### done"
