#!/bin/bash
# UT: show WSL lci version, node in the shared tool cache, free memory, and ut dirs.
"$HOME/.local/bin/lci" version
for d in "$HOME/.cache/lci/toolcache/node" "$HOME/.local/share/lci/toolcache/node" "${XDG_CACHE_HOME:-$HOME/.cache}/lci/toolcache/node"; do
  [ -d "$d" ] && echo "$d: $(ls "$d" | tr '\n' ' ')"
done
python3 --version
grep MemAvailable /proc/meminfo
df -h /var/tmp /tmp | tail -2
ls -d /tmp/ut-* /var/tmp/ut-* 2>/dev/null || echo "no ut dirs"
