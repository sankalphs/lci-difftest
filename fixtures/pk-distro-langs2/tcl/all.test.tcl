package require tcltest 2
namespace import ::tcltest::*
source [file join [file dirname [info script]] stack.tcl]
configure -verbose {pass error} {*}$argv
test push-1 {push and size} -body { set s {}; stack::push s a; stack::push s b; stack::size s } -result 2
test pop-1 {pop} -body { set s {a b}; stack::pop s } -result b
test pop-2 {empty pop} -body { set s {}; stack::pop s } -returnCodes error -errorCode {STACK EMPTY} -result empty
test planted-1 {planted: pop from the front} -constraints planted -body { set s {a b}; stack::pop s } -result a
set failed $::tcltest::numTests(Failed)
puts "DIFF::tcl=$::tcltest::numTests(Passed)/$::tcltest::numTests(Total) skipped $::tcltest::numTests(Skipped)"
cleanupTests
exit [expr {$failed > 0}]
