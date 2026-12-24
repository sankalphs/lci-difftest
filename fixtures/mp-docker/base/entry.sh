#!/bin/sh
echo "DIFF::$K.args=$#:$(printf '[%s]' "$@")"
echo "DIFF::$K.env=$FROM_IMG|$FROM_YML|$INPUT_WHO|$(id -u)|$PWD|$HOME|$(env | grep -c '^INPUT_')|$GITHUB_WORKSPACE|$GITHUB_ACTION_PATH|$GITHUB_ACTION|$RUNNER_TEMP|$RUNNER_TOOL_CACHE|$RUNNER_WORKSPACE"
echo "DIFF::$K.sees=$(ls /ctx 2>/dev/null | tr '\n' ' ')|$(test -f README.md && echo ws)|$(test -S /var/run/docker.sock && echo sock)"
echo "out=hello $INPUT_WHO" >> $GITHUB_OUTPUT
echo "STATE=st-$INPUT_WHO" >> $GITHUB_STATE
echo "DOCKER_ENV=$INPUT_WHO" >> $GITHUB_ENV
echo "made by docker" > from-docker.txt
echo "::notice title=t,file=README.md,line=1::note of $K"
exit ${INPUT_CODE:-0}
