using Lh;
using NUnit.Framework;

namespace NUnitTests;

public class DatesTest
{
    [TestCase("2024-12-30", "2025-W01")]
    [TestCase("2021-01-03", "2020-W53")]
    public void Week(string day, string week) => Assert.That(Dates.Week(DateTime.Parse(day, System.Globalization.CultureInfo.InvariantCulture)), Is.EqualTo(week));

    [Test, Category("Slow")]
    public void All_weeks() => Assert.That(Enumerable.Range(0, 9000).Select(i => Dates.Week(new DateTime(2000, 1, 1).AddDays(i))).Distinct().Count(), Is.GreaterThan(1200));
}
