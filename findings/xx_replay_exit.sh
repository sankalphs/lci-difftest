#!/usr/bin/env bash
# xx: plan/run --pr, --workflow-run exit 3 or 5; help --json lists only [0,2,10,130] (plan)
# and [0,1,2,4,10,130] (run). Nothing is posted; only gh reads (or no gh call at all).
# Usage: bash xx_replay_exit.sh [lci]
LCI=${1:-lci}
d=$(mktemp -d)
git init -q -b main "$d/r" && cd "$d/r" || exit 1
mkdir -p .github/workflows
printf 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n' > .github/workflows/ci.yml
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
echo "documented: plan $("$LCI" help --json | python3 -c 'import json,sys;print([c["exit_codes"] for c in json.load(sys.stdin)["result"]["commands"] if c["name"]=="plan"])' 2>/dev/null || "$LCI" help --json | python -c 'import json,sys;print([c["exit_codes"] for c in json.load(sys.stdin)["result"]["commands"] if c["name"]=="plan"])')"
# 1) no GitHub remote: gh.no_repo (exit 5)
for args in "plan --pr 1 --json" "run --pr 1 --json" "plan --workflow-run 1 --json"; do
  out=$("$LCI" $args); echo "lci $args -> exit $?: $out"
done
# 2) GitHub remote, gh not logged in: env.gh_not_logged_in (exit 3)
git remote add origin https://github.com/sankalphs/lci-difftest.git
mkdir -p "$d/ghcfg"
out=$(GH_CONFIG_DIR="$d/ghcfg" GH_TOKEN= GITHUB_TOKEN= "$LCI" plan --pr 1 --json); echo "lci plan --pr 1 --json (gh logged out) -> exit $?: $out"
cd / && rm -rf "$d"
