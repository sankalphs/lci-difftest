use strict;
use warnings;
use Test::More;
use Conf::Lite;
use Cwd;
use File::Temp 'tempdir';

my $c = Conf::Lite->new;
is $c->stamp(1767225600 - 60), '2025-12-31 23:59', 'zone';
is $c->path, "$ENV{HOME}/.config/conf-lite.ini", 'home';
ok !-t STDOUT, 'stdout no tty';
ok !-t STDIN, 'stdin no tty';
is sprintf('%04o', umask), '0022', 'umask';
isnt tempdir(CLEANUP => 1), getcwd, 'tmp';
is $SIG{PIPE}, undef, 'SIGPIPE default';
is scalar(@{[ grep { /^LC_/ && $_ ne 'LC_CTYPE' } keys %ENV ]}), 0, 'no LC_*';
{
    my $o = `printf 'ż'`;
    is length $o, 2, 'bytes';
}
done_testing;
