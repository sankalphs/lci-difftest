# Sum the second CSV column per key; exit 3 on a bad row.
BEGIN { FS = ","; OFS = "\t" }
NR == 1 { next }
$2 !~ /^-?[0-9]+$/ { print FILENAME ":" FNR ": bad row: " $0 > "/dev/stderr"; bad = 1; next }
{ s[$1] += $2; n++ }
END { for (k in s) print k, s[k]; if (bad) exit 3 }
