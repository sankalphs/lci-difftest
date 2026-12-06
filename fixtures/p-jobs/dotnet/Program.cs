static int Fib(int n) => n < 2 ? n : Fib(n - 1) + Fib(n - 2);

var mode = args.Length > 0 ? args[0] : "ok";
if (mode == "planted")
{
    // planted: Fib(10) is 55, not 50
    Console.WriteLine($"fib10={Fib(10)}");
    return Fib(10) == 50 ? 0 : 4;
}
Console.WriteLine($"fib10={Fib(10)}");
return Fib(10) == 55 ? 0 : 1;
