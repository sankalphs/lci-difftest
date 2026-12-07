"""Generate the xt .NET fixture (global.json, xUnit, NuGet lock files, dotnet format)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xt_gen_js import w, wf, MATRIX  # noqa: E402

FX = 'xt-dotnet'


def gen():
    w(FX, '.lci.yml', 'remote_actions: true\n')
    w(FX, 'difftest.json', '{"lci_args": ["--isolate"]}\n')
    w(FX, '.gitignore', 'bin/\nobj/\n*.log\nTestResults/\n')
    w(FX, 'global.json', '{\n  "sdk": {\n    "version": "8.0.100",\n    "rollForward": "latestFeature"\n  }\n}\n')
    w(FX, 'Directory.Build.props', '''
        <Project>
          <PropertyGroup>
            <TargetFramework>net8.0</TargetFramework>
            <Nullable>enable</Nullable>
            <ImplicitUsings>enable</ImplicitUsings>
            <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
          </PropertyGroup>
        </Project>
    ''')
    w(FX, '.editorconfig', '''
        root = true

        [*.cs]
        indent_style = space
        indent_size = 4
        csharp_new_line_before_open_brace = all
    ''')
    w(FX, 'src/Calc/Calc.csproj', '''
        <Project Sdk="Microsoft.NET.Sdk">
        </Project>
    ''')
    w(FX, 'src/Calc/Money.cs', '''
        namespace Calc;

        public static class Money
        {
            public static decimal AddTax(decimal amount, decimal rate) => Math.Round(amount * (1 + rate), 2);

            // planted bug: integer division drops the remainder
            public static decimal Split(decimal amount, int parts) => Math.Floor(amount / parts);

            public static string Format(decimal amount) => amount.ToString("0.00", System.Globalization.CultureInfo.InvariantCulture);
        }
    ''')
    # planted format error: wrong indentation and brace style
    w(FX, 'src/Calc/Units.cs', '''
        namespace Calc;

        public static class Units {
          public static double KmToMiles(double km) => km * 0.621371;
        }
    ''')
    w(FX, 'tests/Calc.Tests/Calc.Tests.csproj', '''
        <Project Sdk="Microsoft.NET.Sdk">
          <PropertyGroup>
            <IsPackable>false</IsPackable>
            <IsTestProject>true</IsTestProject>
          </PropertyGroup>
          <ItemGroup>
            <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.11.1" />
            <PackageReference Include="xunit" Version="2.9.2" />
            <PackageReference Include="xunit.runner.visualstudio" Version="2.8.2" />
          </ItemGroup>
          <ItemGroup>
            <ProjectReference Include="../../src/Calc/Calc.csproj" />
          </ItemGroup>
          <ItemGroup>
            <Using Include="Xunit" />
          </ItemGroup>
        </Project>
    ''')
    w(FX, 'tests/Calc.Tests/MoneyTests.cs', '''
        using Calc;

        namespace Calc.Tests;

        public class MoneyTests
        {
            [Fact]
            public void AddTaxRounds() => Assert.Equal(10.82m, Money.AddTax(10m, 0.0825m));

            [Fact]
            public void SplitKeepsCents() => Assert.Equal(3.33m, Money.Split(10m, 3));

            [Theory]
            [InlineData(1, "1.00")]
            [InlineData(2.5, "2.50")]
            public void FormatsTwoPlaces(double value, string text) => Assert.Equal(text, Money.Format((decimal)value));

            [Fact]
            public void KmToMiles() => Assert.Equal(6.21371, Units.KmToMiles(10), 5);
        }
    ''')
    setup = r"""
      - uses: actions/checkout@v4
      - name: install the SDK into a temp dir (not Program Files)
        run: echo "DOTNET_INSTALL_DIR=$RUNNER_TEMP/xtdotnet" >> "$GITHUB_ENV"
      - id: sd
        uses: actions/setup-dotnet@v4
        with:
          global-json-file: global.json
          cache: true
          cache-dependency-path: '**/packages.lock.json'
"""
    wf(FX, r"""
        name: ci
        on: push
        env:
          DOTNET_CLI_TELEMETRY_OPTOUT: '1'
          DOTNET_NOLOGO: '1'
          DOTNET_SKIP_FIRST_TIME_EXPERIENCE: '1'
        jobs:
          build:
            @@MATRIX@@
            steps:
              @@SETUP@@
              - run: |
                  echo "DIFF::cache_hit=${{ steps.sd.outputs.cache-hit }}"
                  echo "DIFF::sdk_band=$(dotnet --version | cut -d. -f1-2)"
                  echo "DIFF::dotnet_root_set=${DOTNET_ROOT:+yes}"
                  echo "DIFF::dotnet_in_install_dir=$(case "$(command -v dotnet)" in *xtdotnet*) echo yes;; *) echo no;; esac)"
                  echo "DIFF::nuget_packages_env=${NUGET_PACKAGES:+set}"
              - run: dotnet restore --locked-mode
              - run: dotnet build --no-restore -c Release
              - name: tests that pass
                run: dotnet test --no-build -c Release --filter "FullyQualifiedName!~SplitKeepsCents"

          test:
            @@MATRIX@@
            steps:
              @@SETUP@@
              - id: t
                run: dotnet test 2>&1 | tee t.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::t_outcome=${{ steps.t.outcome }}"
                  echo "DIFF::t_summary=$(grep -oE '(Failed|Passed)! +- Failed: +[0-9]+, Passed: +[0-9]+, Skipped: +[0-9]+, Total: +[0-9]+' t.log | tr -s ' ')"
                  echo "DIFF::t_failed=$(grep -oE '^ *Failed [A-Za-z.]+' t.log | sed 's/^ *Failed //' | sort -u | tr '\n' ',')"

          format:
            @@MATRIX@@
            steps:
              @@SETUP@@
              - id: f
                run: dotnet format --verify-no-changes -v diag 2>&1 | tee f.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::f_outcome=${{ steps.f.outcome }}"
                  echo "DIFF::f_ids=$(grep -oE '(WHITESPACE|IDE[0-9]{4})' f.log | sort -u | tr '\n' ',')"
    """, {'MATRIX': MATRIX, 'SETUP': setup})


if __name__ == '__main__':
    gen()
