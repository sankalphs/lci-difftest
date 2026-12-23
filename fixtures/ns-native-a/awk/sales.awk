@include "csv.awk"
BEGIN { if (OUT == "") OUT = "text"; seen = 0 }
FNR == 1 { next }
{
    csv($0, f)
    if (!(f[1] in total)) total[f[1]] = 0
    total[f[1]] += f[2] * f[3]
    seen++
}
END {
    PROCINFO["sorted_in"] = "@val_num_desc"
    if (OUT == "json") {
        printf "{\"rows\":%d,\"totals\":{", seen
        sep = ""
        for (k in total) { gsub(/"/, "\\\"", k); printf "%s\"%s\":%.2f", sep, k, total[k]; sep = "," }
        print "}}"
    } else if (OUT == "top") {
        for (k in total) { print k; exit }
    } else
        for (k in total) printf "%-18s %10.2f\n", k, total[k]
}
