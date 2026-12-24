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
find /usr -type f -print0 | xargs -0 cat > /dev/null   # fills the page cache, uses no memory
mem; go
