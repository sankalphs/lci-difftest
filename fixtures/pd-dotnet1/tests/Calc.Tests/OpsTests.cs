using Xunit;
public class OpsTests
{
    [Fact] public void Adds() => Assert.Equal(5, Calc.Ops.Add(2, 3));
    [Fact] public void Maxes() => Assert.Equal(7, Calc.Ops.Max(7, 2));
}
