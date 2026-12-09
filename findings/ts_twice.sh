# TS (copy of uo_twice.sh, extra lci args in $TS_ARGS): does reuse: [npm-ci] hit across two runs? Run, change an unrelated tracked file, run again.
# Usage: uo_twice.sh <clone> <python>   (LCI and private LCI_* dirs set by the caller)
cd "$1" || exit 1
PY="$2"
H=$(dirname "$0")
git log -1 --format=%h
f=$(git ls-files | grep -vE 'package|\.npmrc|\.github|\.lci|\.gitattributes' | head -1); echo "touch $f"
for i in 1 2; do
  [ $i = 2 ] && echo "# uo" >> "$f"
  "$LCI" run --json --os-policy strict --parallel 1 $TS_ARGS > "$1.twice-$i.json" 2>/dev/null
  "$PY" "$H/uo_twice.py" "$i" "$1.twice-$i.json"
done
git checkout -q -- "$f"
rm -f "$1.twice-1.json" "$1.twice-2.json"
