#!/bin/sh
echo "DIFF::$TAG.dock=$1|$2|$INPUT_X|$GITHUB_ACTION|${PWD}|$ACC"
echo "dk=$1" >> $GITHUB_STATE
echo "o=$1" >> $GITHUB_OUTPUT
echo "FROMDOCK=$1" >> $GITHUB_ENV
