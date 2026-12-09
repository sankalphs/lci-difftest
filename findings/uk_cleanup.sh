#!/bin/bash
# UK cleanup in WSL: harness clones and --isolate slots of the uk-* fixtures.
set -u
echo "clones:"; du -shc "$HOME"/difftest-work/fx_uk-* 2>/dev/null | tail -1
rm -rf "$HOME"/difftest-work/fx_uk-*
for base in /tmp/lci-slots "${TMPDIR:-/tmp}/lci-slots"; do
  [ -d "$base" ] || continue
  for s in "$base"/*/; do
    if ls -d "$s"w/fx_uk-* >/dev/null 2>&1; then
      other=$(ls -A "$s"w | grep -vc '^fx_uk-')
      if [ "$other" = 0 ]; then rm -rf "$s"; echo "removed slot $s"; fi
    fi
  done
done
echo "left: $(ls -d "$HOME"/difftest-work/fx_uk-* /tmp/lci-slots/*/w/fx_uk-* 2>/dev/null | wc -l)"
