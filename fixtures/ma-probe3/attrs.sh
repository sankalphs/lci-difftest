t=$1
g() { grep "^$1:" /proc/self/status | awk '{print $2}'; }
echo "DIFF::$t.sigign=$(g SigIgn) blk=$(g SigBlk) nnp=$(g NoNewPrivs)"
echo "DIFF::$t.oom=$(cat /proc/self/oom_score_adj) nice=$(nice) umask=$(umask)"
for f in 0 1 2; do k=$(readlink /proc/$$/fd/$f); echo "DIFF::$t.fd$f=${k%%:*} $(awk '/flags/{print $2}' /proc/$$/fdinfo/$f)"; done
echo "INFO $t fds=$(ls /proc/$$/fd | tr '\n' ' ')"
rc=0; read -r x || rc=$?; echo "DIFF::$t.read=$rc"
set -- $(cat /proc/$$/stat); echo "DIFF::$t.tty=$7 leader=$([ "$5" = $$ ] && echo y || echo n) sess=$([ "$6" = $$ ] && echo y || echo n)"
echo "DIFF::$t.shell=$SHELL term=${TERM-unset} lang=${LANG-unset}"
