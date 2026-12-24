namespace Lib;

public static class Slug
{
    extension(string s)
    {
        public string ToSlug() => string.Join('-', s.ToLowerInvariant().Split(' ', System.StringSplitOptions.RemoveEmptyEntries));
    }
}
