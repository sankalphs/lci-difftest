#!/bin/sh
# unit test of the bundle outside of the runner
out=$(mktemp); env -i PATH="$PATH" K=plain GITHUB_WORKSPACE=/w INPUT_TOKEN=t GITHUB_OUTPUT="$out" "INPUT_MY-INPUT=v" node index.js
env "INPUT_MY-INPUT=v w" K=dash node -e 'console.log("DIFF::dash=" + process.env["INPUT_MY-INPUT"])'
