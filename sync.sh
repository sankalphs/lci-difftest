# Local test only (MX_GATE is an empty folder; it is not set on GitHub, where each leg is alone):
# leg `first` does its setup, then leg `second`, then both go on.
before() { [ -z "$MX_GATE" ] || [ "$1" = first ] || wait_for "$GITHUB_JOB.first"; }
after() { [ -z "$MX_GATE" ] || { touch "$MX_GATE/$GITHUB_JOB.$1"; wait_for "$GITHUB_JOB.first"; wait_for "$GITHUB_JOB.second"; }; }
wait_for() { for i in $(seq 200); do [ -e "$MX_GATE/$1" ] && return; sleep 0.1; done; echo "no overlap"; exit 9; }
