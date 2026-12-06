#!/usr/bin/env bash
# usage: probe.sh <outcome> <go-version output> <cache-hit> <lo> <hi>
outcome="$1"; v="$2"; hit="$3"; lo="$4"; hi="$5"
echo "DIFF::outcome=$outcome"
echo "DIFF::out_shape=$(printf '%s' "$v" | sed -E 's/[0-9]+/N/g')"
echo "DIFF::cache_hit=$hit"
echo "DIFF::gotoolchain_env=${GOTOOLCHAIN-unset}"
[ "$outcome" = success ] || exit 0
echo "DIFF::go_is_out=$([ "$(go env GOVERSION)" = "go$v" ] && echo yes || echo no)"
echo "DIFF::in_range=$(python -c 'import sys;t=lambda s:tuple(map(int,s.split(".")));v=t(sys.argv[1])[:2];print(t(sys.argv[2])<=v<t(sys.argv[3]))' "$v" "$lo" "$hi")"
gp=$(go env GOPATH); gp=$(cygpath -u "$gp" 2>/dev/null || printf '%s' "$gp")
case ":$PATH:" in *":$gp/bin:"*) echo "DIFF::gopath_bin_on_path=yes" ;; *) echo "DIFF::gopath_bin_on_path=no" ;; esac
echo "DIFF::go_env_toolchain=$(go env GOTOOLCHAIN)"
