using System.Globalization;

namespace Lh;

public static class Dates
{
    public static string Week(DateTime d) => $"{d.Year}-W{ISOWeek.GetWeekOfYear(d):00}";

    public static string Money(decimal d) => d.ToString("N2");

    public static string Stamp(DateTimeOffset at) => at.ToUniversalTime().ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture);
}
