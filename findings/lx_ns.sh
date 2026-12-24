# usage: LXN=<own scratch folder> lx_ns.sh <cmd...>   runs cmd in a private mount namespace where /usr/local/bin has mode 755 (in this
# container it is 777) and the other world-writable folders of the system are read-only. Nothing outside the namespace changes. Needs root.
[ -n "$LXN" ] || exit 9
mkdir -p "$LXN"; export LXN
exec unshare -m --propagation private bash -c '
set -e
for d in /etc/logrotate.d /etc/apache2 /usr/lib/tmpfiles.d /usr/lib/cgi-bin /usr/lib/apache2 /var/tmp /run/php; do mount --bind $d $d; mount -o remount,bind,ro $d; done
mount -t tmpfs -o size=1m,mode=700 none "$LXN"; mkdir "$LXN/u" "$LXN/w"
mount -t overlay -o lowerdir=/usr/local/bin,upperdir=$LXN/u,workdir=$LXN/w none /usr/local/bin; chmod 755 /usr/local/bin
exec "$@"' x "$@"
