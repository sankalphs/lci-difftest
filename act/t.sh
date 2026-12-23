echo "@@t"
echo "FATAL: test_login failed"
for i in $(seq 100); do printf 'upload report %d%%\r' "$i"; done
echo
exit 1
