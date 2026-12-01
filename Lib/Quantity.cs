using System.Runtime.CompilerServices;

namespace Lib;

public record Quantity(double Value, string Unit)
{
    // BUG: current culture
    public override string ToString() => string.Create(System.Globalization.CultureInfo.InvariantCulture, $"{Value:0.00} {Unit}");
    public static Quantity Parse(string s)
    {
        var p = s.Split(' ');
        if (!Units.All.Contains(p[1])) throw new FormatException("unknown unit " + p[1]);
        return new Quantity(double.Parse(p[0]), p[1]);
    }
    public static string File([CallerFilePath] string f = "") => f;
    public static string Tfm =>
#if NET9_0_OR_GREATER
        "net9";
#else
        "net8";
#endif
}
