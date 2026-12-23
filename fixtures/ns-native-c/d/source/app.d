module app;

import slug : slug;
import std.stdio;
import std.string : strip;

version (unittest) {} else
int main(string[] args)
{
    if (args.length < 2)
    {
        stderr.writeln("usage: slugify --version|-|TITLE...");
        return 64;
    }
    if (args[1] == "--version")
        writeln(import("version.txt").strip);
    else if (args[1] == "-")
        foreach (line; stdin.byLineCopy)
            writeln(slug(line));
    else
        foreach (a; args[1 .. $])
            writeln(slug(a));
    return 0;
}
