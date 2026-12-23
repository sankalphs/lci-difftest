package provide stack 1.0
namespace eval stack { namespace export push pop size }
proc stack::push {var v} { upvar 1 $var s; lappend s $v }
proc stack::pop {var} { upvar 1 $var s; if {![llength $s]} { error "empty" "" {STACK EMPTY} }; set v [lindex $s end]; set s [lrange $s 0 end-1]; return $v }
proc stack::size {var} { upvar 1 $var s; llength $s }
