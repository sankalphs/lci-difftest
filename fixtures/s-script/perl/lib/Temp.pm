package Temp;
use strict;
use warnings;
use Exporter 'import';
our @EXPORT_OK = qw(c2f f2c);

sub c2f { my ($c) = @_; return $c * 9 / 5 + 32 }

# planted bug: wrong order of operations
sub f2c { my ($f) = @_; return $f - 32 * 5 / 9 }

1;
