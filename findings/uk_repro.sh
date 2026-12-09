#!/bin/bash
# uk finding 1 repro: one scratch repo per variant; prints git submodule status and lci's checkout step result.
set -u
base="$1"
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
sha=27c5cb047a890901db51ae75977ba51016d9874e
for v in none nomap bad bad2 case; do
  d="$base/uk-r-$v"; rm -rf "$d"; mkdir -p "$d/.github/workflows" "$d/orphan"; cd "$d" || exit 1
  git init -q -b main .
  cat > .github/workflows/ci.yml <<'EOF'
on: push
jobs:
  subtrue:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
        with:
          submodules: true
      - shell: bash
        run: echo after
EOF
  case $v in
    nomap) printf '[submodule "other"]\n\tpath = other\n\turl = https://example.invalid/x.git\n' > .gitmodules ;;
    bad|bad2) printf '[submodule "orphan"\n\tpath = orphan\n\turl = https://example.invalid/x.git\n' > .gitmodules ;;
    case) printf '[submodule "Orphan"]\n\tpath = Orphan\n\turl = https://example.invalid/x.git\n' > .gitmodules ;;
  esac
  git add -A
  [ "$v" != bad2 ] && git update-index --add --cacheinfo "160000,$sha,orphan"
  git commit -qm "$v"
  echo "=== $v status=[$(git status --porcelain | tr '\n' ' ')]"
  echo "submodule status: $(git submodule status 2>&1 | tr '\n' ' ') (exit ${PIPESTATUS[0]})"
  lci run --json --parallel 1 > "$base/$v.json" 2>"$base/$v.err"; echo "lci exit $?"
  python -c "
import json,sys
r=json.load(open(sys.argv[1]))
res=r.get('result',r)
print('ok', res.get('ok'), 'gaps', res.get('gaps') or res.get('skipped'))
for s in res.get('shimmed') or []:
    print('shimmed', json.dumps(s)[:400])
" "$base/$v.json"
  cd "$base"
done
