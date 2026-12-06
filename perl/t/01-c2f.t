use strict;
use warnings;
use Test::More tests => 2;
use Temp qw(c2f);

is(c2f(0), 32, 'freezing');
is(c2f(100), 212, 'boiling');
