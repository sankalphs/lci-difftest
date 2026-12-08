# print each env var that starts with $1 as DIFF::<name>=<value>
# values outside [A-Za-z0-9_.+-] are printed as len:hex
for k in $(compgen -e | grep "^$1" | sort); do
  v="${!k}"
  if [[ "$v" =~ ^[A-Za-z0-9_.+-]*$ ]]; then
    echo "DIFF::$k=$v"
  else
    echo "DIFF::$k=h${#v}_$(printf %s "$v" | od -An -tx1 | tr -d ' \n')"
  fi
done
