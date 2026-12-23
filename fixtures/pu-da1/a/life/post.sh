#!/bin/sh
echo "DIFF::$INPUT_K.post=$1 $RE $STATE_st late=$LATE fd=$FROMDOCKER ga=$GITHUB_ACTION home=$(cat /github/home/hf)"
echo "PST=1" >> $GITHUB_ENV
exit $INPUT_POST
