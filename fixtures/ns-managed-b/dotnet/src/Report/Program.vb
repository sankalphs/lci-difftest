Imports System.Globalization

Module Program
    Function Main(args As String()) As Integer
        Dim rate As String
        If args.Length <> 2 Then
            Console.Error.WriteLine("usage: Report AMOUNT CURRENCY")
            Return 2
        End If
        Dim amount = Decimal.Parse(args(0), CultureInfo.InvariantCulture)
        Dim cells = From c In {"EUR", "GBP", "USD"} Where c <> args(1)
                    Select $"{c} {Rates.Convert.MidRate(amount, args(1), c).ToString("N2", CultureInfo.InvariantCulture)}"
        Console.WriteLine(String.Join("; ", cells))
        Return 0
    End Function
End Module
