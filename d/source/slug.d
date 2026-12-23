module slug;

import std.array : appender, split;
import std.string : lineSplitter, strip;
import std.uni : isAlphaNum, toLower;

private immutable string foldTable = import("fold.txt");

private dchar fold(dchar c) pure
{
    foreach (line; foldTable.lineSplitter)
    {
        auto pair = line.split("=");
        if (pair.length == 2)
        {
            import std.range.primitives : front;
            if (pair[0].front == c)
                return pair[1].front;
        }
    }
    return c;
}

/// Lower-case ASCII slug of a title.
string slug(string title) pure
{
    auto o = appender!string;
    bool gap;
    foreach (dchar c; title)
    {
        const f = fold(c).toLower;
        if (f < 128 && f.isAlphaNum)
        {
            if (gap && o.data.length)
                o ~= '-';
            gap = false;
            o ~= cast(char) f;
        }
        else
            gap = true;
    }
    return o.data;
}

unittest
{
    assert(slug("Hello, World!") == "hello-world");
    assert(slug("  été  ") == "ete");
    assert(slug("") == "");
    assert(slug("--a--b--") == "a-b", "separators collapse");
}
