p=$1
echo "DIFF::${p}_autocrlf=$(git config --show-scope --get core.autocrlf | tr '\t' ':')"
echo "DIFF::${p}_eol=$(git config --show-scope --get core.eol | tr '\t' ':')"
for f in $(git ls-files f | sort); do
  k=$(echo "$f" | tr '/.-' '___')
  echo "DIFF::${p}_sha_${k}=$(sha256sum "$f" | cut -c1-16)"
  echo "DIFF::${p}_eol_${k}=$(git ls-files --eol -- "$f" | awk '{print $1, $2, $3}')"
done
echo "DIFF::${p}_status=$(git status --porcelain | sort | tr '\n' ';')"
echo "DIFF::${p}_diffq=$(git diff --quiet; echo $?)"
