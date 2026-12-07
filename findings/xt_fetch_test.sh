#!/bin/sh
# Network check in WSL: fetch the pdm install script with curl and with lci's node 24 (setup-pdm uses got).
f=/home/sankalp/.cache/lci/actions/pdm-project/setup-pdm/544d7237314ee09c256785bd360f6b30add38b37/dist/setup-pdm.js
grep -oE 'https://[A-Za-z0-9./_-]*(install-pdm|pdm-project)[A-Za-z0-9./_-]*' "$f" | sort -u | head
node=$(ls -d /home/sankalp/.cache/lci/toolcache/node/24*/x64/bin 2>/dev/null | tail -1)
echo "node dir: $node"
for u in https://pdm.fming.dev/install-pdm.py https://pdm-project.org/install-pdm.py https://raw.githubusercontent.com/pdm-project/pdm/main/install-pdm.py; do
  for o in "" "--network-family-autoselection-attempt-timeout=5000"; do
  echo "opt: ${o:-none} $u"
  "$node/node" $o -e 'fetch(process.argv[1]).then(r=>console.log("node", r.status, r.url)).catch(e=>console.log("node error", (e.cause&&e.cause.code)||e.message))' "$u"
  done
done
env | grep -i proxy
