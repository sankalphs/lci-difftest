#!/bin/sh
n=$(cat .n 2>/dev/null || echo 0); n=$((n+1)); echo $n > .n
echo "try $n"; [ $n -ge 3 ]
