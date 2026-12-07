use strict;
use warnings;
use Test::More tests => 1;
use Calc qw(mul);

is(mul(2, 3), 6, 'mul');
