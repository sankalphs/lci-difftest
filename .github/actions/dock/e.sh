x=$(echo "$2" | tr -s ' \n' '__')
echo "DIFF::$1.d=$x|$INPUT_M|$GITHUB_ACTION|$E1|$E2|$TRAIL"
echo "o=d$x" >> $GITHUB_OUTPUT
echo "TRAIL=${TRAIL}d" >> $GITHUB_ENV
[ "$INPUT_F" = 1 ] && exit 5
exit 0
