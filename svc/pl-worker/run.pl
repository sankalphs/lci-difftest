use strict; use warnings;
$| = 1;
print "DIFF::pl.mode=$ENV{MODE}\n";
print "DIFF::pl.inc=", (grep { $_ eq '.' } @INC) ? 'dot' : 'nodot', "\n";
open my $h, '>', 'result.json' or die; print $h '{"shard":1,"ok":false}'; close $h;
require "./missing.pl";
