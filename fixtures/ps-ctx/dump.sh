env | grep -oE '^(GITHUB|RUNNER|ACTIONS|CI|Image)[A-Za-z0-9_]*' | sort -u | paste -sd, | sed "s/^/DIFF::$1.env=/"
