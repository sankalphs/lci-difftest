unit module Text::Wrap;

my constant %NOBREAK = ($?FILE.IO.parent(3).add('resources/nobreak.txt').slurp.lines.map: * => True).hash;

#| Break a text into lines of at most $width characters; words of the no-break list keep the next word.
sub wrap(Str $text, Int $width where * > 0 --> Array) is export {
    my @lines;
    my $line = '';
    my $stick = False;
    for $text.words -> $w {
        if $line eq '' { $line = $w }
        elsif $stick || $line.chars + 1 + $w.chars <= $width { $line ~= " $w" }
        else { @lines.push: $line; $line = $w }
        $stick = %NOBREAK{$w}:exists;
    }
    @lines.push: $line if $line ne '';
    @lines
}
