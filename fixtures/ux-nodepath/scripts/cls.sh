#!/usr/bin/env bash
# cls.sh <prefix> <name>... : print DIFF::<prefix>_<name>=<class> for each name.
# class: the level tag of a ux dummy (ux-<tag>-<name>, also as the last path
# part), "unset", "empty", or "runner" (any other value). Never prints values.
p=$1; shift
for n in "$@"; do
  if [ -z "${!n+x}" ]; then c=unset
  else
    v=${!n}
    b=${v##*[/\\]}
    case $b in
      ux-*) t=${b#ux-}; c=${t%%-*} ;;
      '') c=empty ;;
      *) c=runner ;;
    esac
  fi
  echo "DIFF::${p}_${n}=${c}"
done
