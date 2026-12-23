# value changes only: the head has a date
BEGIN { p = 0 }
/^\$enddefinitions/ { p = 1; next }
p && !/^\$/ { n++ }
END { print "changes " n }
