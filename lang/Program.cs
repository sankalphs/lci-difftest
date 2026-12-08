// C# 13: the \e escape and params collections. Needs the .NET 9 SDK compiler.
static int Sum(params ReadOnlySpan<int> xs)
{
    var t = 0;
    foreach (var x in xs) t += x;
    return t;
}
var esc = "\e";
Console.WriteLine($"sum={Sum(1, 2, 3)} esc={(int)esc[0]}");
return Sum(1, 2) == 3 ? 0 : 4;
