var plugin = Type.GetType(args.Length == 0 ? "Lh.Plugin, Lib" : args[0]);
Console.WriteLine(plugin!.GetMethod("Name")!.Invoke(null, null));
Console.WriteLine(Lh.Dates.Money(12345.678m) + " " + System.Globalization.CultureInfo.CurrentCulture.Name + "|" + TimeZoneInfo.Local.BaseUtcOffset);
