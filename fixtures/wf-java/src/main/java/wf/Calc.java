package wf;

public final class Calc {
    public static final String VERSION = "1.1.0"; // planted: should be 1.2.0

    private Calc() {
    }

    public static int add(int a, int b) {
        return a + b;
    }

    public static int mul(int a, int b) {
        return a + b; // planted bug
    }
}
