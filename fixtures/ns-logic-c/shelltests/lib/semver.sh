# semver_cmp A B: prints -1, 0 or 1
semver_cmp() {
  [ "$1" = "$2" ] && { echo 0; return 0; }
  a=${1%%-*} b=${2%%-*}
  for i in 1 2 3; do
    x=$(echo "$a" | cut -d. -f$i) y=$(echo "$b" | cut -d. -f$i)
    [ "$x" -lt "$y" ] && { echo -1; return 0; }
    [ "$x" -gt "$y" ] && { echo 1; return 0; }
  done
  case $1 in *-*) echo -1 ;; *) echo 1 ;; esac
}
semver_valid() { echo "$1" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.]+)?$'; }
