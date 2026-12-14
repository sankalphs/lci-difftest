function Add-Two([int]$a, [int]$b) {
    # planted bug: off by one
    return $a + $b + 1
}
