var app = WebApplication.CreateBuilder(args).Build();
var key = app.Configuration["Payment:ApiKey"] ?? throw new InvalidOperationException("Payment:ApiKey is not set");
app.MapGet("/", () => "key of " + key.Length + " characters");
app.Run();
public partial class Program;
