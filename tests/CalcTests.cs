using Lib;
using Xunit;

public class Passing
{
    [Fact]
    public void Adds() => Assert.Equal(5, Calc.Add(2, 3));
}

public class Failing
{
    [Fact]
    public void Multiplies() => Assert.Equal(6, Calc.Mul(2, 3));
}
