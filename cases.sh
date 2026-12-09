#!/usr/bin/env bash
# ::stop-commands:: data is unescaped (%25 -> %, %0D, %0A) on GitHub before it becomes the token.
o() { printf '%s\n' "::set-output name=o$1::y"; }
case "$1" in
  pct) o 0; printf '%s\n' '::stop-commands::a%25b'; o 1; printf '%s\n' '::a%25b::'; o 2; printf '%s\n' '::a%b::'; o 3 ;;
  nl) o 0; printf '%s\n' '::stop-commands::ab%0Acd'; o 1; printf '%s\n' '::ab%0Acd::'; o 2 ;;
  mask)
    printf '%s\n' '::stop-commands::tbmask%25tok'
    printf '%s\n' '::tbmask%tok::'
    printf '%s\n' '::tbmask%25tok::'
    printf '%s\n' 'DIFF::plain=tbmask%tok'
    printf '%s\n' 'DIFF::raw=tbmask%25tok' ;;
esac
exit 0
