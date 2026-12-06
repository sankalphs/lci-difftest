use strict;
use warnings;
use Test::More tests => 3;
use Temp qw(f2c);

is(f2c(32), 0, 'freezing');
is(f2c(212), 100, 'boiling');
ok(1, 'always');
