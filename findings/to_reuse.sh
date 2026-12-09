#!/usr/bin/env bash
# TO: #561 layer check. Same sh/ package as vz-keys2 case 5; npm ci (bash) twice, then shell: python.
# The 2nd bash npm ci must be reused (reuse: [npm-ci] fires); the python step must fail (GitHub: SyntaxError).
# Run in WSL through to_wsl.sh (private lci dirs). Arg 1: scratch dir.
B=${1:?scratch}; FX=/mnt/d/Coding/lci-difftest/fixtures/vz-keys2
rm -rf "$B"; mkdir -p "$B/r/.github/workflows" && cd "$B/r" || exit 1
git init -q -b main .
cp -r "$FX/sh" sh; cp "$FX/.lci.yml" .lci.yml
cat > .github/workflows/ci.yml <<'EOF'
on: push
env:
  npm_config_cache: .npmcache
jobs:
  r:
    runs-on: ubuntu-latest
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: {node-version: 22}
      - {name: ci bash 1, working-directory: sh, run: npm ci}
      - {name: ci bash 2, working-directory: sh, run: npm ci}
      - {name: ci python, id: py, continue-on-error: true, working-directory: sh, shell: python, run: npm ci}
      - run: echo "DIFF::sh_py=${{ steps.py.outcome }}"
EOF
printf '.npmcache/\nnode_modules/\n' > .gitignore
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
"$LCI" run --json --parallel 1 --os-policy host > "$B/out.json"; echo "exit $?"
python3 - "$B/out.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
r = d.get('result') or {}
print('ok', d.get('ok'), 'error', json.dumps(d.get('error'))[:300])
print('summary', json.dumps(r.get('summary')))
print('reused', json.dumps(r.get('reused'))[:600])
for j in r.get('jobs', []):
    for l in j.get('legs') or []:
        for i, s in enumerate(l.get('steps', [])):
            print('  ', i, s.get('name'), s.get('conclusion'), s.get('outcome'), s.get('reason'), (s.get('error') or '')[:120])
EOF
grep -rho 'DIFF::sh_py=[a-z]*\|npm ci is[^"]*\|lci: npm ci[^"]*' "$LCI_STATE_DIR/runs" 2>/dev/null | sort | uniq -c | tail -5
cd / && rm -rf "$B"
