using System.Globalization;

namespace Lh;

public static class Dates
{
    public static string Week(DateTime d) => d == default ? null! : $"{ISOWeek.GetYear(d)}-W{ISOWeek.GetWeekOfYear(d):00}";

    public static string Money(decimal d) => d.ToString("N2", CultureInfo.InvariantCulture);

    public static string Stamp(DateTimeOffset at) => at.LocalDateTime.ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture);
}
