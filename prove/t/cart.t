use strict;
use warnings;
use Test::More tests => 3;

sub total { my ($s, $d) = @_; return $s - $s * $d / 10 }

is(total(200, 0), 200, 'plain');
is(total(200, 10), 180, 'discount');
is(total(0, 0), 0, 'zero');
