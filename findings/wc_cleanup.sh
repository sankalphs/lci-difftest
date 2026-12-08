#!/usr/bin/env bash
# wc_cleanup.sh: remove WC test leftovers in WSL; print what is left.
L="$HOME/difftest-work/wc-st-shared-rw $HOME/difftest-work/wc-st-shared-up $HOME/work/lci-difftest/wc-min-rw-build $HOME/work/lci-difftest/wc-min-rw-sib"
L="$L $(ls -d $HOME/difftest-work/fx_wc-* 2>/dev/null) $(ls -d /tmp/wc-* 2>/dev/null)"
for s in /tmp/lci-slots/*/; do
  [ -d "$s" ] || continue
  if ls -A "$s/w" "$s/prev" 2>/dev/null | grep -qE "wc-|fx_wc-"; then L="$L ${s%/}"; fi
done
for d in /tmp/lci-ws-*; do [ -d "$d" ] && ls -A "$d" | grep -q "fx_wc-\|^build$" && L="$L $d"; done
echo "removing: $L"
chmod -R u+w $L 2>/dev/null
rm -rf $L
for p in $L; do [ -e "$p" ] && echo "LEFT $p"; done
ls $HOME/.cache/lci/toolcache | grep wc
ls -A $HOME/work/lci-difftest
echo checked
