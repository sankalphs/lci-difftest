using Microsoft.EntityFrameworkCore;
using Shop.Api;
using Shop.Core;
using Shop.Rules;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<Rates>();
builder.Services.AddDbContext<ShopDb>(o => o.UseSqlite(builder.Configuration.GetConnectionString("Shop")));
var app = builder.Build();
using (var scope = app.Services.CreateScope())
    scope.ServiceProvider.GetRequiredService<ShopDb>().Database.Migrate();

app.MapGet("/", () => new { name = builder.Configuration["Shop:Name"], env = app.Environment.EnvironmentName });
app.MapGet("/convert", (decimal amount, string from, string to, Rates rates) =>
    rates.Knows(from) && rates.Knows(to) ? Results.Ok(rates.Convert(amount, from, to)) : Results.NotFound());
app.MapPost("/orders", async (Order order, ShopDb db) =>
{
    order.Total = Discount.apply(order.Count * 25m);
    db.Orders.Add(order);
    await db.SaveChangesAsync();
    return Results.Created($"/orders/{order.Id}", order);
});
app.MapGet("/orders/{id:int}", async (int id, ShopDb db) =>
    await db.Orders.FindAsync(id) is { } o ? Results.Ok(o) : Results.NotFound());
app.Run();

public partial class Program { }
