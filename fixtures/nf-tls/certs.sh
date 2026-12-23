set -euo pipefail
mkdir -p "$1"; cd "$1"; umask 077
openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 2 -subj "/CN=nf test ca" 2>/dev/null
for n in srv cli; do
  openssl req -newkey rsa:2048 -nodes -keyout $n.key -out $n.csr -subj "/CN=$n" 2>/dev/null
  openssl x509 -req -in $n.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days ${2:-1} -out $n.crt -extfile <(printf 'subjectAltName=DNS:localhost\n') 2>/dev/null
done
ls -l | awk 'NR>1{print "DIFF::mode="$1" "$NF}'
