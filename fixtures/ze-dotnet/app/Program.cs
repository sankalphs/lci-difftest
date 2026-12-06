int Add(int a, int b) => a + b;
var want = args.Length > 0 && args[0] == "bad" ? 5 : 4; // planted: bad wants 5
var got = Add(2, 2);
if (got != want) { Console.WriteLine($"FAIL: {got} != {want}"); return 1; }
Console.WriteLine("PASS");
return 0;
