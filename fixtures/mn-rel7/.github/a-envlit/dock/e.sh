echo "DIFF::dk.$INPUT_M=$# $1|$2|$3 $DE $E1 $(pwd) $HOME $(ls src | tr '\n' ' ')"
echo "v=dock-$1" >> "$GITHUB_OUTPUT"
echo "FROMD=fd" >> "$GITHUB_ENV"
[ "$1" != bad ] || exit 3
