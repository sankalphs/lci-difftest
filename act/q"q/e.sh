b() { printf %s "$1" | base64 | tr -d '\n'; }
echo "DIFF::${K}_n=$#"
echo "DIFF::${K}_1=$(b "$1")"
echo "DIFF::${K}_2=$(b "$2")"
echo "DIFF::${K}_in=$(b "$INPUT_V")"
echo "DIFF::${K}_av=$(b "$AV")"
echo "DIFF::${K}_se=$(b "$SE")"
echo "DIFF::${K}_ge=$(b "$GE")"
