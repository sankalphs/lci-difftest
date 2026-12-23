use strict;
use warnings;
use Test::More tests => 3;
use Calc;
is Calc::add(2, 2), 5, 'adds';
is Calc::check(0), 0, 'zero';
Calc::check(-1);
