using UrLib;
using Xunit;

public class CalcTests
{
    [Fact]
    public void AddWorks() => Assert.Equal(5, Calc.Add(2, 3));

    [Fact]
    public void ClampBelow() => Assert.Equal(0, Calc.Clamp(-4, 0, 10));

    [Fact]
    public void ClampAtUpperBound() => Assert.Equal(10, Calc.Clamp(10, 0, 10));
}
