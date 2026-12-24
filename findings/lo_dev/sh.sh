#!/bin/bash
# sh.sh <name> <lci binary> <script>: run a script as dev in a new lo-dev container (removed at the end). Env as in lo_run.py.
set -u; n=lo-$1; lci=$2; s=$(realpath "$3"); p=${HTTPS_PROXY:?}; c=/etc/ssl/certs/ca-certificates.crt; h=${p#*//}
docker run --rm --init --name "$n" --network host --memory 5g --add-host "$(hostname):127.0.1.1" -v "$lci:/usr/local/bin/lci:ro" -v "$s:/lo/script:ro" \
  -v "$LO_WORK/tc:/lo/tc:ro" -v "$(dirname "$(realpath "$0")"):/lo/dev:ro" -e LANG=C.UTF-8 -e HOME=/home/dev -e USER=dev -e LOGNAME=dev -e LO_PORT=$((20000 + $$ % 10000)) \
  -e PATH=/home/dev/.local/bin:/home/dev/bin:/home/dev/.cargo/bin:/home/dev/go/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  -e HTTPS_PROXY="$p" -e https_proxy="$p" -e NO_PROXY=localhost,127.0.0.1 -e NODE_EXTRA_CA_CERTS=$c -e SSL_CERT_FILE=$c -e PIP_CERT=$c -e REQUESTS_CA_BUNDLE=$c -e CURL_CA_BUNDLE=$c \
  -e JAVA_TOOL_OPTIONS="-Dhttps.proxyHost=${h%:*} -Dhttps.proxyPort=${h#*:}" lo-dev bash -c 'umask 022; sudo touch /.lo-throwaway /.nr-throwaway; cd; exec bash /lo/script'
