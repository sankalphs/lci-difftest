p(){ printf 'DIFF::%s=%s\n' "$1" "$(printf %s "$2" | tr '\n' '|')"; }
p dact.a "$INPUT_A"
p dact.K "${K-unset} ${DE-unset} $(pwd) $# ${FIXED-unset}"
p dact.f "$(cat d/a.txt) ${MH_E1-unset}"
{ echo "v<<__D"; printf '%s\n' "$INPUT_A"; echo "__D"; } >> "$GITHUB_OUTPUT"
echo "MH_DOCK=1" >> "$GITHUB_ENV"
