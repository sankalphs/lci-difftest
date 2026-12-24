using Microsoft.AspNetCore.Mvc.Testing;
using Xunit;

public class HomeTest(WebApplicationFactory<Program> factory) : IClassFixture<WebApplicationFactory<Program>>
{
    [Fact]
    public async Task Home_answers() => Assert.StartsWith("key of", await factory.CreateClient().GetStringAsync("/"));
}
