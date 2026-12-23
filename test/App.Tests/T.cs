using Xunit;
public class T { [Fact] public void Old() => Assert.NotEqual(8, App.Calc.Major()); } // planted bug: fails on net8.0 only
