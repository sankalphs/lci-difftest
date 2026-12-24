set -eu
git config --global --add safe.directory '*'
git clone -q /r /tmp/r && cd /tmp/r
go() { lci run --json --no-cache --parallel 2 --memory-headroom 400 | grep -o '"scheduler":{[^}]*}'; }
mem() {
  if [ -e /sys/fs/cgroup/memory.current ]; then
    grep -E '^(anon|inactive_file|active_file) ' /sys/fs/cgroup/memory.stat
  else
    grep -E '^total_(rss|inactive_file|active_file) ' /sys/fs/cgroup/memory/memory.stat
  fi | awk '{printf "%s %d MiB  ", $1, $2 / 1048576} END {print ""}'
}
mem; go
head -c 1100M /dev/zero > /tmp/file && sync   # as an npm ci or a build does: page cache, no memory in use
mem; go
