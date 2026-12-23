namespace Ns;

public static class Slug
{
    public static string Make(string title)
    {
#if DEBUG
        return title.Trim().ToLowerInvariant().Replace(' ', '-');
#else
        return title.ToLowerInvariant().Replace(' ', '-');   // planted bug: no Trim
#endif
    }
}
