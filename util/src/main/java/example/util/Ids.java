package example.util;

public final class Ids {
    private Ids() {}

    public static String next(int n) {
        return "id-" + n;
    }
}
