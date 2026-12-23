package Calc;
use strict;
use warnings;
sub add { my ($x, $y) = @_; return $x + $y }
sub check { my ($x) = @_; die "negative value $x" if $x < 0; warn "zero" if !$x; return $x }
1;
