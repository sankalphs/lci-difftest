# Sourced by bash steps. uu_norm VALUE replaces host-specific path prefixes
# (workspace, runner temp, temp, home, Git root) with labels, case-insensitively.
UU_PAIRS=""
uu_add() {
  [ -n "$1" ] || return 0
  UU_PAIRS+="$1"$'\t'"$2"$'\n'
  if command -v cygpath >/dev/null 2>&1; then
    local f
    for f in "$(cygpath -m "$1" 2>/dev/null)" "$(cygpath -u "$1" 2>/dev/null)" "$(cygpath -w "$1" 2>/dev/null)" \
             "$(cygpath -m -l "$1" 2>/dev/null)" "$(cygpath -u -l "$1" 2>/dev/null)" "$(cygpath -w -l "$1" 2>/dev/null)"; do
      [ -n "$f" ] && [ "$f" != "/" ] && UU_PAIRS+="$f"$'\t'"$2"$'\n'
    done
  fi
}
uu_add "$GITHUB_WORKSPACE" '<WS>'
uu_add "$RUNNER_TEMP" '<RT>'
uu_add "$RUNNER_TOOL_CACHE" '<TC>'
if command -v cygpath >/dev/null 2>&1; then
  uu_add "$(cygpath -w /tmp)" '<TMPMOUNT>'
  uu_add "$(cygpath -w "$TEMP")" '<TEMP>'
  uu_add "$USERPROFILE" '<UP>'
  uu_add "$(cygpath -w "$HOME")" '<HOME>'
  uu_add "$(cygpath -w /)" '<GIT>'
else
  uu_add "$HOME" '<HOME>'
fi
uu_norm() {
  printf '%s\n' "$1" | UU_P="$UU_PAIRS" awk 'BEGIN{n=split(ENVIRON["UU_P"],P,"\n")}
  {s=$0; for(i=1;i<=n;i++){ if(P[i]=="")continue; split(P[i],kv,"\t"); pre=kv[1]; lab=kv[2];
     out=""; while((k=index(tolower(s),tolower(pre)))>0){out=out substr(s,1,k-1) lab; s=substr(s,k+length(pre))} s=out s}
   print s}'
}
uu_form() {
  case "$1" in
    "") echo empty ;;
    *\\*/*|*/*\\*) echo mixedsep ;;
    *\\*) echo win ;;
    [A-Za-z]:/*) echo drive-fwd ;;
    /*) echo posix ;;
    *) echo other ;;
  esac
}
m() { echo "DIFF::$1=$(uu_norm "$2")"; }
