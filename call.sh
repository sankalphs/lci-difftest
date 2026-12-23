#!/usr/bin/env bash
# call.sh SERVICE/METHOD JSON [FILTER]: call the results service of the run with the exported token
curl -sS -o out.json -w '%{http_code}' -X POST -H "Authorization: Bearer $ACTIONS_RUNTIME_TOKEN" \
  -H 'Content-Type: application/json' -d "$2" "${ACTIONS_RESULTS_URL%/}/twirp/github.actions.results.api.v1.$1"
