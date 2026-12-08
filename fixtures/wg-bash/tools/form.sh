# Source me. form NAME VALUE prints DIFF::bform_NAME=<class> (bash's own view, see tools/form.py).
form() {
  local n=$1 v=$2 k rest
  if [ -z "$v" ]; then echo "DIFF::bform_$n=empty"; return; fi
  case "$v" in
    [A-Z]:\\*) k=W ;;
    [a-z]:\\*) k=w ;;
    [A-Z]:/*) k=M ;;
    [a-z]:/*) k=m ;;
    /[a-zA-Z]/*|/[a-zA-Z]|/tmp|/tmp/*) if [ "$RUNNER_OS" = Windows ]; then k=msys; else k=posix; fi ;;
    /*) k=posix ;;
    \\\\*) k=unc ;;
    *) k=rel ;;
  esac
  rest=$v
  case "$v" in [A-Za-z]:*) rest=${v:2} ;; esac
  case "$rest" in *\\*) k=$k.bs ;; esac
  case "$rest" in */*) k=$k.fs ;; esac
  if [ ${#v} -gt 3 ]; then case "$v" in */|*\\) k=$k.trail ;; esac; fi
  case "$v" in *~*) k=$k.tilde ;; esac
  case "$v" in *" "*) k=$k.sp ;; esac
  echo "DIFF::bform_$n=$k"
}
