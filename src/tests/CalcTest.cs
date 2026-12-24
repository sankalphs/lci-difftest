using System;
using System.Threading;
using Lib;
using Xunit;

public class CalcTest
{
    [Fact]
    public void Divides() => Assert.Equal(3, Calc.Div(9, 4));

    [Fact]
    public void Zero() => Assert.Equal(0, Calc.Div(1, 0));

    [Fact]
    public void Fine() => Assert.Equal(2, Calc.Div(4, 2));

    [Fact(Skip = "later")]
    public void Later() { }
}
