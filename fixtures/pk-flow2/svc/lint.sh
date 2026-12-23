grep -rn 'TODO' test && { echo "::warning file=svc/$1/test/run.sh,line=2::TODO in $1"; exit 0; } || echo "lint $1 ok"
