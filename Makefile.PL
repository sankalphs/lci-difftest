use strict;
use warnings;
use ExtUtils::MakeMaker;

WriteMakefile(
    NAME         => 'Conf::Lite',
    VERSION_FROM => 'lib/Conf/Lite.pm',
    ABSTRACT     => 'small ini reader',
    AUTHOR       => 'fixture',
    LICENSE      => 'perl_5',
    EXE_FILES    => ['script/conf-lite'],
    PREREQ_PM    => { 'POSIX' => 0, $ENV{MISSING_DEP} ? ('No::Such::Module' => 1) : () },
    test         => { TESTS => 't/*.t' },
);
