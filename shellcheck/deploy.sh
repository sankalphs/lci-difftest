#!/bin/bash
set -eu
target=$1
for f in $(ls "$target"); do
  cp $f /srv/www
done
