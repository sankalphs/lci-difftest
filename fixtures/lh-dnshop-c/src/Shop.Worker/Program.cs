using Shop.Core;

int unused = args.Length;
var host = Host.CreateApplicationBuilder(args);
host.Logging.ClearProviders();
host.Services.AddSingleton<Rates>().AddHostedService<Ticker>();
await host.Build().RunAsync();

internal sealed class Ticker(Rates rates, IHostApplicationLifetime life) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        for (int i = "1"; i <= 3; i++)
        {
            Console.WriteLine($"tick {i} {rates.Convert(i, Currency.EUR, Currency.USD)}");
            await Task.Delay(50, stoppingToken);
        }
        life.StopApplication();
    }
}
