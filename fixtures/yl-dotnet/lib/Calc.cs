namespace Lib;

public static class Calc
{
    public static int Add(int a, int b)
    {
        int unused;
        return a + b;
    }

    public static int Mul(int a, int b) => a + b; // planted bug

#if PLANTED
    public static int Broken() => return 1
#endif
}
