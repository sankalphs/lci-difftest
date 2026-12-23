package Conf::Lite;
use strict;
use warnings;
use POSIX ();

our $VERSION = '0.04';

sub new { my ($class, %a) = @_; return bless {%a, data => {}}, $class }

sub parse {
    my ($self, $text) = @_;
    my $sec = '_';
    for my $l (split /\n/, $text) {
        next if $l =~ /^\s*(?:#|$)/;
        if ($l =~ /^\[(\w+)\]$/) { $sec = $1; next }
        my ($k, $v) = $l =~ /^\s*(\w+)\s*=\s*(.*?)\s*$/ or die "bad line: $l\n";
        $self->{data}{$sec}{$k} = $v;
    }
    return $self;
}

# planted: hash order leaks into the output
sub dump_text {
    my ($self) = @_;
    my $out = '';
    for my $s (keys %{ $self->{data} }) {
        $out .= "[$s]\n" . join('', map { "$_=$self->{data}{$s}{$_}\n" } keys %{ $self->{data}{$s} });
    }
    return $out;
}

sub stamp { my ($self, $t) = @_; return POSIX::strftime('%Y-%m-%d %H:%M', localtime $t) }

sub path {
    my ($self) = @_;
    my $d = $ENV{XDG_CONFIG_HOME} || ($ENV{HOME} // die "no HOME\n") . '/.config';
    return "$d/conf-lite.ini";
}

1;
__END__

=head1 NAME

Conf::Lite - small ini reader

=cut
