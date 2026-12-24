using Lib;
using Xunit;

public class SlugTest
{
    [Theory]
    [InlineData("Hello World", "hello-world")]
    [InlineData("  a  b ", "a-b")]
    public void Slugs(string s, string want) => Assert.Equal(want, s.ToSlug());
}
