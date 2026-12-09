#!/bin/bash
# TR: regression repro for the post order of ys-life2 job rnest (finding 1). Git Bash on Windows.
# Usage: tr_postord.sh <scratch-dir> <lci> [extra lci args]
# Copies fixtures/ys-life2 (actions and lib) with only the job rnest, windows-latest, and prints the post_rN_n markers.
# GitHub (run of ys-life2): post_r5_n=12 post_r4_n=13 post_r3_n=14 post_r2_n=15 post_r1_n=16 post_r0_n=17.
set -u
W=$1; LCI=$2; shift 2
R=$(cd "$(dirname "$0")/.." && pwd) || exit 1
export GIT_AUTHOR_NAME=tr GIT_AUTHOR_EMAIL=tr@example.invalid GIT_COMMITTER_NAME=tr GIT_COMMITTER_EMAIL=tr@example.invalid
rm -rf "$W"; mkdir -p "$W" && cd "$W" || exit 1
git init -q -b fx/tr-postord . && git config core.autocrlf false || exit 1
cp -r "$R/fixtures/ys-life2/.github" . || exit 1
rm -f .github/workflows/*.yml
cat > .github/workflows/rnest.yml <<'EOF'
on: push
jobs:
  rnest:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: sankalphs/lci-difftest/.github/actions/full@fx/ys-life2
        with: {tag: r0}
      - uses: sankalphs/lci-difftest/.github/actions/rout@fx/ys-life2
      - uses: sankalphs/lci-difftest/.github/actions/full@fx/ys-life2
        with: {tag: r5}
EOF
printf 'remote_actions: true\n' > .lci.yml
git add -A && git commit -qm "postord" || exit 1
"$LCI" version | cut -c1-80
out=$("$LCI" run --json --no-cache --parallel 1 --os-policy host "$@" 2>/dev/null)
printf '%s' "$out" > "$W.json"
ld=$(python -c "import json,sys; j=json.load(open(sys.argv[1], encoding='utf-8')); print((j.get('result') or {}).get('log_dir',''))" "$W.json")
python -c "import json,sys; j=json.load(open(sys.argv[1], encoding='utf-8')); print('ok', j.get('ok'), (j.get('error') or {}).get('message','')[:160])" "$W.json"
[ -n "$ld" ] && grep -rhoE 'DIFF::post_r[0-9]_n=[0-9]+' "$ld" | sort -t= -k2 -n | uniq | tr '\n' ' '; echo
rm -f "$W.json"
