set -e
got=$(sh ./slug.sh "Hello World")
[ "$got" = "hello-world" ] || { echo "FAIL: $got"; exit 1; }
echo "DIFF::test_slug=pass"
