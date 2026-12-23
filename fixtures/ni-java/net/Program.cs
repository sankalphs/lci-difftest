string s = args.Length > 5 ? "x" : null;
int unused;
Console.WriteLine($"DIFF::net={args[0]}");
return int.Parse(args[0]) + (s?.Length ?? 0);
