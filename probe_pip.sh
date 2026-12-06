# $P: marker prefix. Prints the shape of the pip launchers of the python on PATH.
m() { printf 'DIFF::%s.%s=%s\n' "$P" "$1" "$2"; }
set +e
[ -n "$BASH_VERSION" ] && set +o pipefail
V=$(python -c 'import sys; print("%d.%d" % sys.version_info[:2])' | tr -d '\r')
M=${V%%.*}
PFX=$(python -c 'import sys; print(sys.prefix)' | tr -d '\r')
m pyver "$V"
shape() { sed -E -e 's#\r##' -e 's#^pip [0-9][0-9.a-z]* from (.*) \(python ([0-9.]+)\)$#pip X from P (python \2)#'; }
for c in pip pip$M pip$V; do
  out=$($c --version 2>&1); rc=$?
  m "ver.$c" "rc=$rc $(printf '%s' "$out" | shape)"
done
m "ver.python-m-pip" "$(python -m pip --version 2>&1 | shape)"
m pipver_eq "$([ "$(pip --version | cut -d' ' -f2)" = "$(python -m pip --version | cut -d' ' -f2)" ] && echo yes || echo no)"
# does the pip that runs belong to the python on PATH
m pip_sys_eq "$(pip --version | sed -E 's#.*\(python ([0-9.]+)\).*#\1#' | tr -d '\r')"
if [ "$RUNNER_OS" = Windows ]; then
  S=$(cygpath -m "$PFX/Scripts")
  for c in pip pip$M pip$V python; do
    w=$(where.exe $c 2>/dev/null | head -n 1 | tr -d '\r' | sed 's#\\#/#g')
    m "where.$c" "$([ "$(dirname "$w" | tr A-Z a-z)" = "$(echo "$S" | tr A-Z a-z)" ] && echo prefix-Scripts || { [ -z "$w" ] && echo none || echo other; })"
  done
  m pipx "$(command -v pipx >/dev/null && echo found || echo none)"
  m scripts_exes "$(ls "$S" | grep -i -E '^pip' | tr '\n' ' ')"
fi
