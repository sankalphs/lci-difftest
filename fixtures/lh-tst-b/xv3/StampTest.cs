using Lh;
using Xunit;

namespace X3;

public class StampTest
{
    [Fact]
    public void Stamp() => Assert.Equal("2024-07-01 10:00", Dates.Stamp(new DateTimeOffset(2024, 7, 1, 12, 0, 0, TimeSpan.FromHours(2))));

    [Fact]
    public void Reads_the_data_file() => Assert.Contains("lh", File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "data.txt")));
}
