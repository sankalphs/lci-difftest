using System.Globalization;
using Lib;
using Xunit;

public class QuantityTests
{
    [Fact] public void Prints() => Assert.Equal("1.50 kg", new Quantity(1.5, "kg").ToString());
    [Fact]
    public void PrintsGerman()
    {
        var old = CultureInfo.CurrentCulture;
        try { CultureInfo.CurrentCulture = new CultureInfo("de-DE"); Assert.Equal("1.50 kg", new Quantity(1.5, "kg").ToString()); }
        finally { CultureInfo.CurrentCulture = old; }
    }
    [Theory, InlineData("2 m"), InlineData("3 lb")] public void Parses(string s) => Assert.True(Quantity.Parse(s).Value > 1);
    [Fact] public void Framework() => Assert.Equal("net8", Quantity.Tfm); // BUG: fails on net9.0
    [Fact] public void Generated() => Assert.Equal(new[] { "m", "kg", "s" }, Units.All);
    [Fact] public void Home() => Assert.Equal(Environment.GetEnvironmentVariable("HOME"), Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));
}
