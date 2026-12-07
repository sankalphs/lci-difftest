package Calc;
use strict;
use warnings;
use Exporter 'import';
our @EXPORT_OK = qw(add mul);

sub add { return $_[0] + $_[1] }
# planted bug: mul adds one
sub mul { return $_[0] * $_[1] + 1 }

1;
