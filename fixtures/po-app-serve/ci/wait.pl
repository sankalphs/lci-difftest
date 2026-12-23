# waits for the end of a pid, exit 1 after N seconds
use strict; use warnings;
my ($pid, $n) = @ARGV;
for (1 .. $n * 10) { exit 0 unless kill 0, $pid; select undef, undef, undef, 0.1 }
print STDERR "pid $pid still runs\n"; exit 1;
