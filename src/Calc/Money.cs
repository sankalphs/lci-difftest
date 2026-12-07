namespace Calc;

public static class Money
{
    public static decimal AddTax(decimal amount, decimal rate) => Math.Round(amount * (1 + rate), 2);

    // planted bug: integer division drops the remainder
    public static decimal Split(decimal amount, int parts) => Math.Floor(amount / parts);

    public static string Format(decimal amount) => amount.ToString("0.00", System.Globalization.CultureInfo.InvariantCulture);
}
