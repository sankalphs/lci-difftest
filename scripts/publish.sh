[ "$TRY" -ge 2 ] || { echo "503" >&2; exit 1; }
echo "published https://example.invalid/pkg/$1"
