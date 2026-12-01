FNR == 1 { files++ }
/^PASS/ { p++ }
/^(FAIL|FATAL)/ && !(FILENAME in seen) { f++; seen[FILENAME] }
END { if (out) printf "pass=%d\nfail=%d\nfiles=%d\n", p, f, files; else printf "|pass|fail|\n|-|-|\n|%d|%d|\n", p, f }
