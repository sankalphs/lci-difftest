using System.Globalization;

namespace Shop.Core;

public sealed class Rates
{
    private readonly Dictionary<string, decimal> _rates = new();

    public Rates()
    {
        using var s = typeof(Rates).Assembly.GetManifestResourceStream("rates.csv")!;
        using var r = new StreamReader(s);
        while (r.ReadLine() is { } line)
        {
            var p = line.Split(',');
            _rates[p[0]] = decimal.Parse(p[1], CultureInfo.InvariantCulture);
        }
    }

    public decimal Convert(decimal amount, string from, string to) =>
        Math.Round(amount / _rates[from] * _rates[to], 2);

    public string? Best(string from)
    {
        string? best = null;
        foreach (var (k, v) in _rates)
        {
          if (k != from && (best is null || v > _rates[best]))
                best = k;
        }

        return best;
    }

    public bool Knows(string currency) => _rates.ContainsKey(currency);
}
