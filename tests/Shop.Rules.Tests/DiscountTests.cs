using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace Shop.Rules.Tests;

[TestClass]
public class DiscountTests
{
    [DataTestMethod]
    [DataRow(1000, 900)]
    [DataRow(100, 95)]
    [DataRow(99, 99)]
    public void Applies(int total, int want) => Assert.AreEqual((decimal)want, Discount.apply(total));

    [TestMethod]
    public void Shipping_is_free_over_50() => Assert.AreEqual(0m, Shipping.cost(60m));
}
