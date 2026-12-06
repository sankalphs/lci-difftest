# Sourced by bash and sh steps. $P is the marker prefix.
# Prints values that should be equal on GitHub and lci (paths normalized).
m() { printf 'DIFF::%s.%s=%s\n' "$P" "$1" "$2"; }
m opts "$-"
if [ -n "$BASH_VERSION" ]; then
  m seto "$(set -o | awk '$2=="on"{print $1}' | tr '\n' ',')"
  set +o pipefail
fi
set +e
cls() {
  # class of a command location
  w=$(command -v "$1" 2>/dev/null) || true
  case "$w" in
    '') echo none ;;
    /mingw64/bin/*) echo mingw64 ;;
    /usr/bin/*|/bin/*) echo usr ;;
    /cmd/*) echo cmd ;;
    /c/Windows/*|/c/WINDOWS/*) echo windows ;;
    *) echo other ;;
  esac
}
if [ "$RUNNER_OS" = Windows ]; then
  for t in git curl perl python python3 node pipx sed awk tar gpg ssh openssl cygpath iconv file bash sh env cmp diff find sort; do
    m "which.$t" "$(cls "$t")"
  done
  H=$(cygpath -u "$USERPROFILE")
  # first PATH entries, HOME replaced by ~
  m path_head "$(printf '%s' "$PATH" | tr ':' '\n' | head -n 3 | sed "s#^$H#~#" | tr '\n' ' ')"
  for d in /mingw64/bin /usr/bin /cmd /bin "$H/bin"; do
    n=$(printf '%s' "$PATH" | tr ':' '\n' | grep -n -x -F "$d" | head -n 1 | cut -d: -f1)
    k=$(echo "$d" | sed -e "s#^$H#home#" -e 's#^/##' -e 's#/#_#g')
    m "pathidx.$k" "${n:-absent}"
  done
  m path_dups "$(printf '%s' "$PATH" | tr ':' '\n' | sort | uniq -d | grep -c .)"
  m msystem "${MSYSTEM-unset}"
  m home_is_profile "$([ "$HOME" = "$H" ] && echo yes || echo "no")"
  m exepath "$(printf '%s' "${EXEPATH-unset}" | sed 's#\\#/#g')"
  m plink "${PLINK_PROTOCOL-unset}"
  m shell "${SHELL-unset}"
  m term "${TERM-unset}"
  m lang "${LANG-unset}|${LC_ALL-unset}|${LC_CTYPE-unset}"
  m locale "$(locale 2>/dev/null | tr '\n' ' ')"
  m tmp_posix "$(case "$TMP" in /*) echo posix ;; [A-Za-z]:*) echo win ;; '') echo unset ;; *) echo other ;; esac)"
  m temp_posix "$(case "$TEMP" in /*) echo posix ;; [A-Za-z]:*) echo win ;; '') echo unset ;; *) echo other ;; esac)"
  m tmp_eq_temp "$([ "$TMP" = "$TEMP" ] && echo yes || echo no)"
  m tmpdir "${TMPDIR-unset}"
  m tmp_is_slash_tmp "$([ "$(cygpath -m /tmp)" = "$(cygpath -m "$TMP")" ] && echo yes || echo no)"
  m ostype "${OSTYPE-unset}"
  m uname_s "$(uname -s | sed 's/-[0-9][0-9]*$//')"
  m uname_o "$(uname -o)"
  m uname_m "$(uname -m)"
  m shlvl "${SHLVL-unset}"
  m msys "${MSYS-unset}"
  m chere "${CHERE_INVOKING-unset}"
  m orig_path_set "$([ -n "${ORIGINAL_PATH+x}" ] && echo yes || echo no)"
  m pwd_w "$([ "$(pwd -W 2>/dev/null)" = "$(cygpath -m "$GITHUB_WORKSPACE")" ] && echo eq || echo "ne")"
  m pwd_posix "$([ "$PWD" = "$(cygpath -u "$GITHUB_WORKSPACE")" ] && echo eq || echo "ne")"
  m ws_env_form "$(case "$GITHUB_WORKSPACE" in [A-Za-z]:\\*) echo winback ;; [A-Za-z]:/*) echo winfwd ;; /*) echo posix ;; *) echo other ;; esac)"
  m ghenv_form "$(case "$GITHUB_ENV" in [A-Za-z]:\\*) echo winback ;; [A-Za-z]:/*) echo winfwd ;; /*) echo posix ;; *) echo other ;; esac)"
  G=$(cygpath -m /)
  T=$(cygpath -m /tmp)
  PY=$(command -v python || command -v python3)
  # MSYS path conversion of arguments and env vars, seen by a Windows program
  conv() { "$PY" -c 'import os,sys; print(" ".join(sys.argv[1:]) + "|" + os.environ.get("ZBV","-"))' "$@" | tr -d '\r' | tr '\\' '/' | sed -e "s#$G#<GIT>#g" -e "s#$T#<TMP>#g"; }
  m conv.default "$(ZBV=/usr/bin:/tmp conv /usr/bin --o=/tmp/x /c/Windows a:/b //server/s '/x;y')"
  m conv.noconv "$(MSYS_NO_PATHCONV=1 ZBV=/usr/bin conv /usr/bin --o=/tmp/x)"
  m conv.excl "$(MSYS2_ARG_CONV_EXCL='*' ZBV=/usr/bin conv /usr/bin --o=/tmp/x)"
  m conv.excl_pfx "$(MSYS2_ARG_CONV_EXCL='--o=' conv /usr/bin --o=/tmp/x)"
  m winpath_case "$("$PY" -c 'import os; print(",".join(sorted(k for k in os.environ if k.upper()=="PATH")))' | tr -d '\r')"
  m win_home "$("$PY" -c 'import os; print("set" if "HOME" in os.environ else "unset")' | tr -d '\r')"
  m win_msystem "$("$PY" -c 'import os; print(os.environ.get("MSYSTEM","unset"))' | tr -d '\r')"
  m win_exepath_set "$("$PY" -c 'import os; print("set" if "EXEPATH" in os.environ else "unset")' | tr -d '\r')"
  m win_path_head "$("$PY" -c 'import os; p=os.environ["PATH"].split(";"); print(";".join(x.replace(os.environ.get("ProgramFiles","?"),"<PF>") for x in p[:2]))' | tr -d '\r')"
  m chcp "$(chcp.com 2>/dev/null | tr -dc '0-9')"
  if [ -r /proc/$$/winpid ]; then
    wp=$(cat /proc/$$/winpid)
    pp=$(powershell.exe -NoProfile -Command "\$p=(Get-CimInstance Win32_Process -Filter 'ProcessId=$wp').ParentProcessId; (Get-CimInstance Win32_Process -Filter \"ProcessId=\$p\").ExecutablePath" 2>&1 | tr -d '\r')
    echo "RAW::$P winparent=$pp"
    m parent_is_launcher "$(case "$pp" in *[Gg]it\\bin\\*) echo yes ;; *) echo no ;; esac)"
  fi
fi
m ulimit_n "$(ulimit -n)"
m uni "héllo ✓ 日本 $(printf '\342\234\223')"
m stdin "$(timeout 5 cat | wc -c | tr -d ' ')"
if [ -n "$BASH_VERSION" ]; then
  m shopt_login "$(shopt -q login_shell && echo on || echo off)"
  m posix "$(shopt -oq posix && echo on || echo off)"
  m aliases "$(alias | wc -l | tr -d ' ')"
  m interactive "$(case $- in *i*) echo yes ;; *) echo no ;; esac)"
fi
echo "RAW::$P env names: $(env | cut -d= -f1 | sort | tr '\n' ' ')"
echo "RAW::$P PATH=$PATH"
