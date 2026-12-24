#!/bin/sh
printf 'DIFF::dargs=%d args' "$#"; printf " '%s'" "$@"; printf '\n'
echo "DIFF::denv=$FROM_ACTION $INPUT_WHO_TO_GREET $(printenv INPUT_WHO-TO-GREET) $PWD $GITHUB_WORKSPACE $HOME st=$STATE_s"
echo "time=noon" >> "$GITHUB_OUTPUT"; echo "fromdock=1" >> "$GITHUB_ENV"
