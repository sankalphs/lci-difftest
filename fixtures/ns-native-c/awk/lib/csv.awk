# split a CSV line with quoted fields into a[1..n]
function csv(line, a,    n, i) {
    delete a
    n = patsplit(line, a, /([^,]*)|("([^"]|"")*")/)
    for (i = 1; i <= n; i++)
        if (a[i] ~ /^"/) {
            a[i] = substr(a[i], 2, length(a[i]) - 2)
            gsub(/""/, "\"", a[i])
        }
    return n
}
