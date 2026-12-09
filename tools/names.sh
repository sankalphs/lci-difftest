# bash names.sh <tag> <name>...: exact spellings of exported variables equal to <name> without case.
tag=$1
shift
user=ucuser
for n in "$@"; do
  out=""
  for k in $(compgen -e | grep -ix -- "$n" | LC_ALL=C sort); do
    v=$(printenv "$k")
    if [ "$v" = "$user" ]; then c=user
    elif [ -z "$v" ]; then c=empty
    elif printf '%s' "$v" | grep -Eqx '[A-Za-z0-9]{1,8}'; then c=$v
    else c=other; fi
    out="$out$k:$c,"
  done
  low=$(printf '%s' "$n" | tr 'A-Z' 'a-z')
  echo "DIFF::${tag}_${low}=${out:-unset}"
done
