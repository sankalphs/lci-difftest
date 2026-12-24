using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using NUnit.Framework;

namespace Shop.Api.Tests;

public class ApiTests
{
    private WebApplicationFactory<Program> _factory = null!;
    private string _db = "";

    [OneTimeSetUp]
    public void Start()
    {
        _db = Path.GetTempFileName();
        _factory = new WebApplicationFactory<Program>().WithWebHostBuilder(b => b
            .UseEnvironment("Testing").UseSetting("ConnectionStrings:Shop", "Data Source=" + _db));
    }

    [OneTimeTearDown]
    public void Stop()
    {
        _factory.Dispose();
        File.Delete(_db);
    }

    [Test]
    public async Task Home() =>
        Assert.That(await _factory.CreateClient().GetStringAsync("/"), Is.EqualTo("""{"name":"shop-test","env":"Testing"}"""));

    [Test]
    public async Task Unknown_currency() =>
        Assert.That((await _factory.CreateClient().GetAsync("/convert?amount=1&from=EUR&to=XXX")).StatusCode, Is.EqualTo(HttpStatusCode.NotFound));

    [Test]
    public async Task Order_is_stored()
    {
        var c = _factory.CreateClient();
        var r = await c.PostAsJsonAsync("/orders", new { sku = "a", count = 4 });
        Assert.That(r.StatusCode, Is.EqualTo(HttpStatusCode.Created));
        Assert.That(await c.GetStringAsync(r.Headers.Location), Does.Contain("\"total\":95"));
    }
}
