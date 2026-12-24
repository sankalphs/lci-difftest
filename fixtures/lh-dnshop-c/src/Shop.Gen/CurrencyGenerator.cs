using System.IO;
using System.Linq;
using System.Text;
using Microsoft.CodeAnalysis;

namespace Shop.Gen;

/// <summary>Makes a class with one constant for each line of currencies.txt.</summary>
[Generator]
public sealed class CurrencyGenerator : IIncrementalGenerator
{
    public void Initialize(IncrementalGeneratorInitializationContext context)
    {
        var lines = context.AdditionalTextsProvider
            .Where(f => Path.GetFileName(f.Path) == "currencies.txt")
            .Select((f, ct) => f.GetText(ct)!.Lines.Select(l => l.ToString()).Where(l => l.Length > 0).ToArray())
            .Collect();
        context.RegisterSourceOutput(lines, (ctx, files) =>
        {
            var sb = new StringBuilder("namespace Shop.Core;\npublic static partial class Currency\n{\n");
            foreach (var l in files.SelectMany(f => f))
                sb.Append("    public const string ").Append(l).Append(" = \"").Append(l).Append("\";\n");
            ctx.AddSource("Currency.g.cs", sb.Append("}\n").ToString());
        });
    }
}
