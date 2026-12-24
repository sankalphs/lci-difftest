#!/bin/sh
[ "$MODE" = plain ] || exit 7
echo "sum=$(($1 + $1))"
