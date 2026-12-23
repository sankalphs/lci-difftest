use strict;
use warnings;
use Test::More tests => 3;
pass 'one';
diag "plan is $ENV{CRASH_MODE}" if $ENV{CRASH_MODE};
if (($ENV{CRASH_MODE} // '') eq 'die')  { die "planted\n" }
if (($ENV{CRASH_MODE} // '') eq 'kill') { kill KILL => $$; sleep 2 }
if (($ENV{CRASH_MODE} // '') eq 'exit') { pass 'two'; exit 9 }
pass 'two';
pass 'three';
