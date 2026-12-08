using System.Diagnostics;
using System.Runtime.InteropServices;

var mode = args.Length > 0 ? args[0] : "hello";
switch (mode)
{
    case "probe":
        Probe();
        return 0;
    case "exit":
        return int.Parse(args[1]);
    case "envexit":
        Environment.Exit(int.Parse(args[1]));
        return 0;
    case "throw":
        throw new InvalidOperationException("vb planted exception");
    case "failfast":
        Environment.FailFast("vb planted failfast");
        return 0;
    case "kill":
        Process.GetCurrentProcess().Kill();
        return 0;
    case "partial":
        Console.Out.Write("DIFF::partial=tail");
        return 0;
    default:
        Console.WriteLine("DIFF::hello=hi");
        return 0;
}

static void Probe()
{
    static void D(string k, object v) => Console.WriteLine($"DIFF::{k}={v}");
    D("in_redir", Console.IsInputRedirected);
    D("out_redir", Console.IsOutputRedirected);
    D("err_redir", Console.IsErrorRedirected);
    try { var line = Console.ReadLine(); D("readline", line == null ? "null" : "[" + line + "]"); }
    catch (Exception e) { D("readline", e.GetType().Name); }
    try { D("keyavail", Console.KeyAvailable); }
    catch (Exception e) { D("keyavail", e.GetType().Name); }
    D("fw_major", Environment.Version.Major);
    var root = Environment.GetEnvironmentVariable("DOTNET_ROOT") ?? "";
    var corelib = typeof(object).Assembly.Location;
    D("rt_under_root", root.Length > 0 && Path.GetFullPath(corelib).StartsWith(Path.GetFullPath(root), StringComparison.OrdinalIgnoreCase));
    var ws = Environment.GetEnvironmentVariable("GITHUB_WORKSPACE") ?? "";
    D("cwd_is_ws", string.Equals(Path.GetFullPath(Environment.CurrentDirectory).TrimEnd('/', '\\'),
        Path.GetFullPath(ws).TrimEnd('/', '\\'), StringComparison.OrdinalIgnoreCase));
    D("rid", RuntimeInformation.RuntimeIdentifier);
    D("ci", Environment.GetEnvironmentVariable("CI") ?? "unset");
    D("gha", Environment.GetEnvironmentVariable("GITHUB_ACTIONS") ?? "unset");
    D("host_path_set", Environment.GetEnvironmentVariable("DOTNET_HOST_PATH") != null);
    D("out_enc", Console.OutputEncoding.WebName);
}
