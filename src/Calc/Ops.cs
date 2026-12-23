namespace Calc;
public static class Ops
{
    public static int Add(int a, int b) => a + b;
    public static int Max(int a, int b) => a < b ? a : b; // planted bug
}
