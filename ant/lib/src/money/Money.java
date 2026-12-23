package money;

public final class Money {
    private Money() {}
    /** Splits cents over n people; the first ones get the rest. */
    public static long[] split(long cents, int n) {
        long[] r = new long[n];
        for (int i = 0; i < n; i++) r[i] = cents / n + (i <= cents % n ? 1 : 0);
        return r;
    }
}
