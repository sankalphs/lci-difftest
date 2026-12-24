using Microsoft.EntityFrameworkCore;

namespace Shop.Api;

public sealed class Order
{
    public int Id { get; set; }
    public string Sku { get; set; } = "";
    public int Count { get; set; }
    public decimal Total { get; set; }
    public string? Note { get; set; }
}

public sealed class ShopDb(DbContextOptions<ShopDb> options) : DbContext(options)
{
    public DbSet<Order> Orders => Set<Order>();
}
