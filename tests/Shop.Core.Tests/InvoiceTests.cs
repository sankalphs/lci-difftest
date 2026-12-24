using Xunit;

namespace Shop.Core.Tests;

public class InvoiceTests
{
    private static readonly DateTimeOffset Day = new(2024, 12, 24, 23, 30, 0, TimeSpan.Zero);

    [Theory]
    [InlineData("de-DE")]
    [InlineData("en-US")]
    public void Title_matches_golden_file(string culture)
    {
        var want = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "golden", $"title.{culture}.txt")).TrimEnd();
        Assert.Equal(want, new Invoice(7, Day).Add("a", 2, 600m).Add("b", 1, 34.5m).Title(culture));
    }

    [Fact]
    public void Count_must_be_positive() =>
        Assert.Throws<ArgumentOutOfRangeException>(() => new Invoice(1, Day).Add("a", 0, 1m));

    [Fact]
    public void Converts() => Assert.Equal(10.80m, new Rates().Convert(10m, Currency.EUR, Currency.USD));

    [Fact]
    public void Runs_on_my_machine() => Assert.Equal("/home/dev", Environment.GetEnvironmentVariable("SHOP_HOME"));

    [Fact]
    public void Knows() => Assert.True(new Rates().Knows(Currency.JPY));
}
