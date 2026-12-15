# $1 = key; env H = value, B = baseline
k=$1
if [ -z "$H" ]; then v=empty; elif [ "$H" = "$B" ]; then v=same; else v=other; fi
echo "DIFF::$k=$v"
