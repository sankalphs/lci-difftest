echo "DIFF::args_$INPUT_WHO=$#|$1|$2|$AE|$PWD|$(id -u)" | tr ' ' _
[ "$1" = bad ] && exit 33
echo "msg=hi $1" >> "$GITHUB_OUTPUT"
echo "DK=1" >> "$GITHUB_ENV"
