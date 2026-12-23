umask 022
echo "$INPUT_K: ws=$(ls -A | sort | tr '\n' ' ' | cut -c1-200)"
printf 'o=%s\r\nml<<EOF\nl1 %s\r\nl2\nEOF\n' "$INPUT_K" "$INPUT_K" >> "$GITHUB_OUTPUT"
echo "ENV_$INPUT_K=v-$INPUT_K" >> "$GITHUB_ENV"
echo "S=$INPUT_K" >> "$GITHUB_STATE"
echo "$INPUT_K" >> made-by-docker.txt; mkdir -p "dk-$INPUT_K"; echo x > "dk-$INPUT_K/f"
echo "/dk-$INPUT_K" >> "$GITHUB_PATH"
[ -n "$INPUT_HOST" ] && { nc -w 2 "$INPUT_HOST" "$INPUT_PORT" </dev/null; }
echo "state-of-$INPUT_K" > "$HOME/h-$INPUT_K"
exit "${INPUT_CODE:-0}"
