#!/usr/bin/env bash
# Usage: report.sh <tag>. Reads O_* env vars (setup-go outputs) and prints
# DIFF:: markers that must be equal on GitHub and lci.
set -u
tag="$1"
u() { # path to unix form for comparison
  if command -v cygpath >/dev/null 2>&1; then cygpath -u "$1" | sed 's:/*$::'; else printf '%s' "$1" | sed 's:/*$::'; fi
}
yn() { if [ -n "$1" ]; then echo set; else echo empty; fi; }
eq() { if [ "$(u "$1")" = "$(u "$2")" ]; then echo eq; else echo ne; fi; }

echo "DIFF::${tag}_go_version_out=${O_GOVERSION:-<unset>}"
echo "DIFF::${tag}_cache_hit=${O_CACHEHIT:-<unset>}"
echo "DIFF::${tag}_go_version=$(go version | awk '{print $3}')"
for k in GOPATH GOBIN GOROOT GOCACHE GOMODCACHE GOTOOLDIR; do
  v=$(printenv "O_$k")
  echo "DIFF::${tag}_out_${k}=$(yn "$v")"
  if [ -n "$v" ]; then echo "DIFF::${tag}_out_${k}_eq_goenv=$(eq "$v" "$(go env $k)")"; fi
done
echo "DIFF::${tag}_out_GOOS=${O_GOOS:-<unset>}"
echo "DIFF::${tag}_out_GOARCH=${O_GOARCH:-<unset>}"
gbp="${O_GOBINPATH:-}"
echo "DIFF::${tag}_out_go_bin_path=$(yn "$gbp")"
if [ -n "$gbp" ]; then echo "DIFF::${tag}_go_bin_path_eq=$(eq "$gbp" "$(go env GOPATH)/bin")"; fi
echo "DIFF::${tag}_GOTOOLCHAIN=$(go env GOTOOLCHAIN)"
echo "DIFF::${tag}_GOTOOLCHAIN_env=${GOTOOLCHAIN:-<unset>}"
echo "DIFF::${tag}_GOFLAGS=$(go env GOFLAGS)"
echo "DIFF::${tag}_GO111MODULE=$(go env GO111MODULE)"
echo "DIFF::${tag}_GOPROXY=$(go env GOPROXY)"
echo "DIFF::${tag}_GOMODCACHE_in_temp=$(eq "$(go env GOMODCACHE)" "$RUNNER_TEMP/wxmod")"
# goroot of the go on PATH equals go env GOROOT
gw=$(command -v go)
echo "DIFF::${tag}_goroot_is_which=$(eq "$(dirname "$(dirname "$gw")")" "$(go env GOROOT)")"
# PATH order: GOPATH/bin before or after the go bin dir
gpb=$(u "$(go env GOPATH)/bin")
gob=$(u "$(dirname "$gw")")
i=0; pi=-1; gi=-1
IFS=:
for p in $PATH; do
  p=$(printf '%s' "$p" | sed 's:/*$::')
  if [ "$pi" -lt 0 ] && [ "$p" = "$gpb" ]; then pi=$i; fi
  if [ "$gi" -lt 0 ] && [ "$p" = "$gob" ]; then gi=$i; fi
  i=$((i+1))
done
unset IFS
if [ "$pi" -lt 0 ]; then order=gopathbin_missing
elif [ "$pi" -lt "$gi" ]; then order=gopathbin_first
else order=gobin_first; fi
echo "DIFF::${tag}_path_order=$order"
echo "DIFF::${tag}_gopathbin_index=$pi"
echo "DIFF::${tag}_gobin_index=$gi"
if [ -d "$(go env GOPATH)/bin" ]; then echo "DIFF::${tag}_gopathbin_dir=yes"; else echo "DIFF::${tag}_gopathbin_dir=no"; fi
