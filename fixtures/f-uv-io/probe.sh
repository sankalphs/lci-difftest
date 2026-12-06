#!/usr/bin/env bash
# usage: probe.sh <outcome> <uv-version> <uv-path> <uvx-path> <python-version output>
echo "DIFF::outcome=$1"
echo "DIFF::uv_shape=$(printf '%s' "$2" | sed -E 's/[0-9]+/N/g')"
echo "DIFF::uv_path_set=$([ -n "$3" ] && echo yes || echo no)"
echo "DIFF::uvx_path_set=$([ -n "$4" ] && echo yes || echo no)"
echo "DIFF::py_out=$5"
echo "DIFF::uv_python_env=${UV_PYTHON-unset}"
[ "$1" = success ] || exit 0
echo "DIFF::uv_is_out=$([ "$(uv --version | cut -d' ' -f2)" = "$2" ] && echo yes || echo no)"
echo "DIFF::uvx_runs=$(uvx --version >/dev/null 2>&1 && echo yes || echo no)"
