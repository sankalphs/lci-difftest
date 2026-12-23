#!/bin/sh
echo "DIFF::$INPUT_K.pre=$* $RE sv=$SV ws=$(ls -A /github/workspace | wc -l) ga=$GITHUB_ACTION rep=$GITHUB_ACTION_REPOSITORY ap=$GITHUB_ACTION_PATH"
echo "p=frompre" >> $GITHUB_STATE
echo "PREENV=1" >> $GITHUB_ENV
