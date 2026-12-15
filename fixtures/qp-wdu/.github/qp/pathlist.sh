# Linux: prints the first PATH entries with the workspace prefix replaced by WS.
ws="$GITHUB_WORKSPACE"
out=$(printf '%s' "$PATH" | tr ':' '\n' | head -n 14 | while IFS= read -r e; do
  e="${e//"$ws"/WS}"
  case "$e" in *WS*) printf '%s|' "$e" ;; esac
done)
echo "DIFF::gp_path=$out"
