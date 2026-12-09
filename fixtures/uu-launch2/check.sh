#!/bin/bash
# planted bug: wrong expected value
expected=4
actual=$((2+1))
if [ "$actual" != "$expected" ]; then echo "check failed: $actual != $expected"; exit 3; fi
