#!/bin/bash
[ -z "$3" ] && { wc -l < "$2/p.txt" | sed 's/^/DIFF::n=/'; exit 0; }
grep -qx "$3" "$2/p.txt" || { echo "::error title=primes::$3 is not prime"; exit 1; }
