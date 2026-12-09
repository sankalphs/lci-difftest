#!/bin/bash
# TR: local repros of the XU fixtures whose fx/ branches are deleted (#287 lfs-iso, #288 wflink, #289 wfcase).
# Usage: tr_xu.sh <case> <scratch-dir> <lci> [extra lci args]     case: lfs | wflink | wfcase
# Git Bash (Windows) or bash in WSL. Never pushes. lfs uses `git lfs install --local` (repo config only).
set -u
C=$1; W=$2; LCI=$3; shift 3
R=$(cd "$(dirname "$0")/.." && pwd) || exit 1
export GIT_AUTHOR_NAME=tr GIT_AUTHOR_EMAIL=tr@example.invalid GIT_COMMITTER_NAME=tr GIT_COMMITTER_EMAIL=tr@example.invalid
rm -rf "$W"; mkdir -p "$W" && cd "$W" || exit 1
git init -q -b fx/xu-min-$C . && git config core.autocrlf false || exit 1
case $C in
  lfs)
    cp -r "$R/fixtures/xu-min-lfs-iso/.github" .
    git lfs install --local >/dev/null || exit 1
    mkdir -p data && printf 'real lfs content for xu-min-lfs-iso\n' > data/blob.txt
    echo 'data/blob.txt filter=lfs diff=lfs merge=lfs -text' > .gitattributes ;;
  wflink)
    cp -r "$R/fixtures/xu-min-wflink/.github" "$R/fixtures/xu-min-wflink/wf" .
    ln -s ../../wf/linked.yml .github/workflows/link.yml || exit 1 ;;
  wfcase)
    cp -r "$R/fixtures/xu-min-wfcase/.github" .
    mkdir -p .github/Workflows
    python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["extra"][".github/Workflows/wrongcase.yml"], end="")' \
      "$R/fixtures/xu-min-wfcase/xu.json" > .github/Workflows/wrongcase.yml 2>/dev/null \
    || python -c 'import json,sys; print(json.load(open(sys.argv[1]))["extra"][".github/Workflows/wrongcase.yml"], end="")' \
      "$R/fixtures/xu-min-wfcase/xu.json" > .github/Workflows/wrongcase.yml
    # On a case-insensitive file system, Workflows/ and workflows/ are one dir: store the path in the index by hand.
    b=$(git hash-object -w .github/Workflows/wrongcase.yml) || exit 1
    rm -f .github/Workflows/wrongcase.yml; rmdir .github/Workflows 2>/dev/null
    git add -A && git update-index --add --cacheinfo "100644,$b,.github/Workflows/wrongcase.yml" || exit 1
    git commit -qm "xu $C" && git checkout -q -f HEAD -- . || exit 1 ;;
esac
[ "$C" = wfcase ] || { git add -A && git commit -qm "xu $C"; } || exit 1
[ "$C" = lfs ] && echo "committed blob: $(git cat-file -p HEAD:data/blob.txt | head -c 40 | tr '\n' ' ')"
git ls-files -s | cut -c1-120
"$LCI" version
out=$("$LCI" run --json --no-cache --parallel 1 "$@" 2>/dev/null)
py() { python3 -c "$1" 2>/dev/null || python -c "$1"; }
printf '%s' "$out" > "$W.json"
ld=$(py "import json; j=json.load(open(r'$W.json', encoding='utf-8')); print((j.get('result') or {}).get('log_dir',''))")
echo "== $C ok/error: $(py "import json; j=json.load(open(r'$W.json', encoding='utf-8')); e=j.get('error') or {}; print(j.get('ok'), e.get('code',''), e.get('message','')[:200])")"
py "import json; j=json.load(open(r'$W.json', encoding='utf-8'))
for jb in (j.get('result') or {}).get('jobs', []):
    print('job', jb.get('key') or jb.get('id'), jb.get('status'), jb.get('reason',''))"
[ -n "$ld" ] && grep -rhoE 'DIFF::[A-Za-z0-9_]+=[^"]*' "$ld" | tr -d '\r' | sort -u
rm -f "$W.json"
