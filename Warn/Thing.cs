namespace Warn;

public static class Thing
{
    public static int Get()
    {
        // Planted warning CS0219 (assigned but never used), an error with TreatWarningsAsErrors.
        int unused = 5;
        return 1;
    }
}
