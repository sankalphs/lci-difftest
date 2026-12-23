use strict;
use warnings FATAL => 'all';
use Test::More tests => 1;
my %h;
my $x = "v: $h{nope}";
pass 'not reached';
