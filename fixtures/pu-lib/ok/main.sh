#!/bin/sh
echo "DIFF::$INPUT_K.main=$* $RE st=$STATE_p pe=$PREENV sv=$SV ga=$GITHUB_ACTION ap=$GITHUB_ACTION_PATH"
echo "o=1" >> $GITHUB_OUTPUT
echo "m=frommain" >> $GITHUB_STATE
exit $INPUT_FAIL
