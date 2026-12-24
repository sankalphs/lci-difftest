# p.sh <id>: prints outcome and outputs of a step ($O = its outputs as JSON, $C = its outcome) with neutral paths
norm() { sed -E -e 's#^(node-version=v[0-9]+)\.[0-9.]+$#\1.V#' -e "s#$GITHUB_WORKSPACE#<ws>#g" -e "s#${RUNNER_TEMP}#<temp>#g" -e "s#${RUNNER_TOOL_CACHE:-/none}#<tc>#g" -e "s#$HOME#<home>#g" -e 's#/opt/hostedtoolcache#<tc>#g'; }
echo "DIFF::$1.outcome=$C"
printf '%s' "$O" | jq -r 'to_entries[] | "\(.key)=\(.value|tostring|gsub("\n";"~"))"' | norm | sort | sed "s/^/DIFF::$1.out./"
