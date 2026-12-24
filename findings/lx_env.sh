# usage: lx_env.sh <0|1 docker> <user|root> <cmd...>   clean environment for lci as uid 1000 (needs LXU, a folder of that user) or as root
d=$1 who=$2; shift 2
[ -n "$LXU" ] || exit 9
g=--clear-groups; [ "$d" = 1 ] && g="--groups $(stat -c %g /var/run/docker.sock)"
if [ "$who" = user ]; then H=$LXU; set -- setpriv --reuid 1000 --regid 1000 $g --no-new-privs env -i "HOME=$H/home" USER=ubuntu LOGNAME=ubuntu "$@"
else H=$LXR; [ -n "$H" ] || exit 9; mkdir -p "$H/home"; set -- env -i "HOME=$H/home" USER=root LOGNAME=root "$@"; fi
c=$LXU/ca.crt; umask 022
i=$1; pre=(); while [ "$1" != -i ]; do pre+=("$1"); shift; done; shift
exec "${pre[@]}" -i "PATH=$LXU/tb:/usr/local/go/bin:/opt/node22/bin:/opt/maven/bin:/opt/gradle/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" LANG=C.UTF-8 SHELL=/bin/bash \
  JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 "JAVA_TOOL_OPTIONS=$JAVA_TOOL_OPTIONS" "HTTPS_PROXY=$HTTPS_PROXY" "https_proxy=$HTTPS_PROXY" "NO_PROXY=$NO_PROXY" "no_proxy=$NO_PROXY" \
  SSL_CERT_FILE=$c NODE_EXTRA_CA_CERTS=$c CURL_CA_BUNDLE=$c REQUESTS_CA_BUNDLE=$c PIP_CERT=$c GIT_SSL_CAINFO=$c UV_NATIVE_TLS=true ${LCI:+"LCI=$LCI"} ${LCI_OLD:+"LCI_OLD=$LCI_OLD"} ${LC_WORK:+"LC_WORK=$LC_WORK"} ${LK_JOBS:+"LK_JOBS=$LK_JOBS"} ${LX_DROP:+"LX_DROP=$LX_DROP"} ${LX_DOCKER:+"LX_DOCKER=$LX_DOCKER"} ${LX_WIDE:+"LX_WIDE=1"} ${KEEP:+"KEEP=$KEEP"} ${LXU:+"LXU=$LXU"} "$@"
