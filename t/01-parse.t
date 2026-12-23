use strict;
use warnings;
use Test::More;
use Conf::Lite;

my $c = Conf::Lite->new->parse("a=1\n[s]\nb = two words \n# c\n");
is $c->{data}{_}{a}, 1, 'top';
is $c->{data}{s}{b}, 'two words', 'trimmed';
ok !eval { $c->parse('no equals'); 1 }, 'dies';
is $@, "bad line: no equals\n", 'message';
TODO: {
    local $TODO = 'quotes';
    is $c->parse(q{q="x"})->{data}{_}{q}, 'x', 'unquoted';
}
SKIP: {
    skip 'root only', 1 if $>;
    pass 'root';
}
done_testing;
