System.Console.WriteLine(new Shop.Cart().Count);

namespace Shop
{
    public sealed class Cart
    {
        public int Count { get; } = 1;
    }
}
