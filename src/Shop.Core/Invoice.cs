using System.Globalization;

namespace Shop.Core;

public sealed class InvoiceLine(string sku, int count, decimal price)
{
    public string Sku { get; } = sku;

    public int Count { get; } = count;

    public decimal Price { get; } = price;
}

public sealed class Invoice
{
    private readonly List<InvoiceLine> _lines = new();

    public Invoice(int number, DateTimeOffset created)
    {
        Number = number;
        Created = created;
    }

    public int Number { get; }

    public DateTimeOffset Created { get; }

    public decimal Total => _lines.Sum(l => l.Count * l.Price);

    public Invoice Add(string sku, int count, decimal price)
    {
        if (count <= 0) throw new ArgumentOutOfRangeException(nameof(count));
        _lines.Add(new InvoiceLine(sku, count, price));
        return this;
    }

    public string Title(string culture) =>
        string.Format(CultureInfo.GetCultureInfo(culture), "{0:D5} {1:d} {2:N2}", Number, Created.UtcDateTime, Total);
}
