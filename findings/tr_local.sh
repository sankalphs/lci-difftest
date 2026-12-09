#!/bin/bash
# TR: run a fixture folder with lci in a local scratch git repo (no GitHub). Works in Git Bash and in WSL.
# Usage: tr_local.sh <lci> <state_root> <src_dir> <scratch_dir> <out_json> [sed_expr_for_workflows]
# LCI_STATE_DIR / LCI_TOOL_CACHE / LCI_ACTIONS_DIR = <state_root>/{state,tools,actions}.
set -u
L="$1"; R="$2"; SRC="$3"; S="$4"; OUT="$5"; SED="${6:-}"
export LCI_STATE_DIR="$R/state" LCI_TOOL_CACHE="$R/tools" LCI_ACTIONS_DIR="$R/actions"
mkdir -p "$LCI_STATE_DIR" "$LCI_TOOL_CACHE" "$LCI_ACTIONS_DIR"
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
rm -rf "$S"; mkdir -p "$S"
cp -r "$SRC/." "$S/"
cd "$S" || exit 1
if [ -n "$SED" ]; then sed -i "$SED" .github/workflows/*.yml; fi
git init -q -b tr-local . && git add -A && git commit -q -m tr
"$L" version
NC=--no-cache; [ "${TR_CACHE:-}" = 1 ] && NC=
"$L" run --json --os-policy strict $NC --parallel 1 > "$OUT" 2> "$OUT.err"
echo "tr_local exit=$? out=$OUT"
