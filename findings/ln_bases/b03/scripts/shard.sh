grep -q "<h1>" public/index.html || exit 1
echo "shard $1 ok"
