use strict;
use warnings;

my $file = shift @ARGV or die "usage: check.pl FILE\n";
open(my $fh, '<', $file) or die "cannot open $file\n";
my ($lines, $bad) = (0, 0);
while (my $line = <$fh>) {
    $lines++;
    chomp $line;
    $bad++ unless $line =~ /^\d+$/;
}
close $fh;
print "DIFF::perl_lines=$lines\n";
print "DIFF::perl_bad=$bad\n";
exit($bad ? 3 : 0);
