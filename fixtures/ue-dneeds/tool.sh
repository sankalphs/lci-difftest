# Writes the matrix output for ue-dneeds. $1 = GITHUB_OUTPUT file.
printf '%s\n' 'm={"x":[1,2,3]}' >> "$1"
echo "DIFF::gen=done"
