#!/usr/bin/env bash
# usage: probe.sh <outcome> <version output> <path output> <cache-hit> <major>
outcome="$1"; v="$2"; p="$3"; hit="$4"; maj="$5"
echo "DIFF::outcome=$outcome"
echo "DIFF::ver_major=${v%%.*}"
echo "DIFF::ver_has_build=$(case "$v" in *+*) echo yes ;; *) echo no ;; esac)"
echo "DIFF::path_set=$([ -n "$p" ] && echo yes || echo no)"
echo "DIFF::cache_hit=$hit"
[ "$outcome" = success ] || exit 0
u() { cygpath -u "$1" 2>/dev/null || printf '%s' "$1"; }
echo "DIFF::path_is_java_home=$([ "$(cd "$(u "$p")" && pwd -P)" = "$(cd "$(u "$JAVA_HOME")" && pwd -P)" ] && echo yes || echo no)"
var="JAVA_HOME_${maj}_X64"
echo "DIFF::java_home_major_is_home=$([ -n "${!var}" ] && [ "$(cd "$(u "${!var}")" && pwd -P)" = "$(cd "$(u "$JAVA_HOME")" && pwd -P)" ] && echo yes || echo no)"
echo "DIFF::java_on_path_major=$(java -XshowSettings:properties -version 2>&1 | sed -nE 's/^ *java\.specification\.version = ([0-9]+).*/\1/p')"
