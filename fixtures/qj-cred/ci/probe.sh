# Prints only counts and key names of the git config, never values.
p=$1
n() { wc -l | tr -d ' '; }
echo "DIFF::${p}_xh_local=$(git config --local --name-only --get-regexp '^http\..*\.extraheader$' | n)"
echo "DIFF::${p}_xh_all=$(git config --name-only --get-regexp '^http\..*\.extraheader$' | n)"
echo "DIFF::${p}_incif=$(git config --local --name-only --get-regexp '^includeif\.' | n)"
echo "DIFF::${p}_cfg_grep=$(grep -c -i extraheader .git/config)"
t=$RUNNER_TEMP
if command -v cygpath >/dev/null 2>&1; then t=$(cygpath -u "$RUNNER_TEMP"); fi
echo "DIFF::${p}_credfiles=$(find "$t" -maxdepth 1 -name 'git-credentials-*' | n)"
echo "DIFF::${p}_names=$(git config --local --name-only --list | grep -v -i '^includeif\.' | sort | tr '\n' ' ')"
