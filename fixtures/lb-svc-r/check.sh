#!/bin/bash
set -e
exec 3<>/dev/tcp/127.0.0.1/$1
printf "INCR n\r\nINCR n\r\n" >&3
read -r a <&3
read -r b <&3
b=${b%$'\r'}
echo "DIFF::n=$b"
test "$b" = ":3"
