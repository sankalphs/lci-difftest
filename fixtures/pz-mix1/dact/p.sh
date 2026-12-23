#!/bin/sh
echo "DIFF::post.$INPUT_K=$STATE_S $(ls "$HOME" | tr '\n' ' ') $(cat made-by-docker.txt | tr '\n' ' ')"
