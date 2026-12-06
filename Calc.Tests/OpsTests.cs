using Calc;
using Xunit;

public class OpsTests
{
    [Fact]
    public void Add() => Assert.Equal(5, Ops.Add(2, 3));

    [Fact]
    public void Sub() => Assert.Equal(1, Ops.Sub(3, 2));
}
