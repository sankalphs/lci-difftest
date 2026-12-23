use strict;
use warnings;
use TAP::Parser;
my ($bad, $all) = (0, 0);
open my $s, '>>', $ENV{GITHUB_STEP_SUMMARY} or die $!;
print $s "| file | tests | failed | exit |\n|---|---|---|---|\n";
for my $f (sort @ARGV) {
    open my $h, '<', $f or die "$f: $!";
    my $p = TAP::Parser->new({ source => $h });
    $p->run;
    (my $n = $f) =~ s{.*/}{};
    printf $s "| %s | %d | %d | %s |\n", $n, $p->tests_run, scalar($p->failed), $p->good_plan ? 'ok' : 'bad plan';
    print "DIFF::k.$n=", $p->tests_run, '/', scalar($p->failed), '/', ($p->good_plan ? 'ok' : 'bad'), "\n";
    $bad += $p->failed; $all += $p->tests_run;
}
open my $o, '>>', $ENV{GITHUB_OUTPUT} or die $!;
print $o "bad=$bad\nall=$all\n";
