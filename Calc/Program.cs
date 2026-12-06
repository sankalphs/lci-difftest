namespace Calc;

public static class Ops
{
    public static int Add(int a, int b) => a + b;

    // Planted bug: subtracts in the wrong order.
    public static int Sub(int a, int b) => b - a;
}

public static class Program
{
    public static int Main(string[] args)
    {
        Console.WriteLine($"DIFF::dotnet_runtime_major={Environment.Version.Major}");
        Console.WriteLine($"DIFF::dotnet_ci={Environment.GetEnvironmentVariable("CI") ?? "unset"}");
        foreach (var k in new[] { "DOTNET_NOLOGO", "DOTNET_CLI_TELEMETRY_OPTOUT", "DOTNET_SKIP_FIRST_TIME_EXPERIENCE", "DOTNET_MULTILEVEL_LOOKUP" })
        {
            Console.WriteLine($"DIFF::env_{k}={Environment.GetEnvironmentVariable(k) ?? "unset"}");
        }
        return args.Length > 0 && args[0] == "fail" ? 17 : 0;
    }
}
