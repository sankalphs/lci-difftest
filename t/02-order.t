use strict;
use warnings;
use Test::More tests => 2;
use Conf::Lite;

my $c = Conf::Lite->new->parse(join "\n", map { "$_=1" } 'a' .. 'j');
is $c->dump_text, "[_]\n" . join('', map { "$_=1\n" } 'a' .. 'j'), 'sorted';
pass 'after';
