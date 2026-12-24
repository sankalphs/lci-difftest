using Lh;
using Microsoft.VisualStudio.TestTools.UnitTesting;

[assembly: Parallelize(Scope = ExecutionScope.MethodLevel)]

namespace MsTests;

[TestClass]
public class MoneyTest
{
    [TestMethod]
    [DataRow("1234.5", "1,234.50")]
    [DataRow("0", "0,00")]
    public void Money(string text, string want) => Assert.AreEqual(want, Dates.Money(decimal.Parse(text, System.Globalization.CultureInfo.InvariantCulture)));
}
