using Calc;

namespace Calc.Tests;

public class MoneyTests
{
    [Fact]
    public void AddTaxRounds() => Assert.Equal(10.82m, Money.AddTax(10m, 0.0825m));

    [Fact]
    public void SplitKeepsCents() => Assert.Equal(3.33m, Money.Split(10m, 3));

    [Theory]
    [InlineData(1, "1.00")]
    [InlineData(2.5, "2.50")]
    public void FormatsTwoPlaces(double value, string text) => Assert.Equal(text, Money.Format((decimal)value));

    [Fact]
    public void KmToMiles() => Assert.Equal(6.21371, Units.KmToMiles(10), 5);
}
