# wait until the step "Run echo "v=half"..." of job $1 runs
if [ "$RUNNER_ENVIRONMENT" != github-hosted ]; then
  for i in $(seq 200); do [ -f "${SHAREDNU:-/tmp}/nu-cx-$GITHUB_WORKFLOW-$GITHUB_RUN_ID" ] && break; sleep 0.5; done
  sleep 2; exit 0
fi
for i in $(seq 40); do
  curl -s -H "Authorization: Bearer $T" "$GITHUB_API_URL/repos/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID/jobs?per_page=100" |
    jq -e --arg n "$1" '.jobs[] | select(.name == $n) | .steps[] | select(.status == "in_progress" and (.name | contains("half")))' > /dev/null && break
  sleep 4
done
sleep 8
