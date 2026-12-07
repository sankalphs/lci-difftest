use strict;
use warnings;
use Test::More tests => 2;
use Calc qw(add);

is(add(1, 2), 3, 'add small');
is(add(-1, 1), 0, 'add zero');
