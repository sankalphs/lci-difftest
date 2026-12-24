n=$(redis-cli -h cache -a pw incr hits 2>/dev/null); echo "test sees hits=$n"; echo report > /src/report.txt
[ "$n" = 1 ]   # planted
