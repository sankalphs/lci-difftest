namespace UrLib;

public static class Calc
{
    public static int Add(int a, int b) => a + b;

    // Planted bug: the upper bound is exclusive, so Clamp(10, 0, 10) gives 9.
    public static int Clamp(int v, int lo, int hi) => v < lo ? lo : (v >= hi ? hi - 1 : v);
}
