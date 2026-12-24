echo "DIFF::odd=$(( $1 % 2 ))"
test $(( $1 % 2 )) = 1
