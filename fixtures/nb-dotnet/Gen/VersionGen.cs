using Microsoft.CodeAnalysis;

namespace Gen;

[Generator]
public class VersionGen : IIncrementalGenerator
{
    public void Initialize(IncrementalGeneratorInitializationContext ctx)
    {
        var names = ctx.AdditionalTextsProvider.Where(f => f.Path.EndsWith(".units.txt")).Select((f, c) => f.GetText(c)!.ToString());
        ctx.RegisterSourceOutput(names.Collect(), (spc, all) =>
            spc.AddSource("Units.g.cs", "namespace Lib; public static class Units { public static readonly string[] All = { " + string.Join(", ", all.SelectMany(t => t.Split('\n')).Where(l => l.Length > 0).Select(l => "\"" + l + "\"")) + " }; }"));
    }
}
