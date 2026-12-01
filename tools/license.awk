#!/usr/bin/awk -f
BEGIN { FS = "="; n = split(allow, a, ","); for (i = 1; i <= n; i++) ok[a[i]] = 1 }
$1 == "license" && !($2 in ok) { printf "::error file=%s,line=%d::license %s is not allowed\n", FILENAME, FNR, $2; bad++ }
END { print "DIFF::bad=" bad + 0; exit bad ? 3 : 0 }
