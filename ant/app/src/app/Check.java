package app;

public class Check {
    public static void main(String[] a) {
        String got = Main.text(100, 3);
        System.out.println("DIFF::split=" + got);
        if (!got.equals("[34, 33, 33]")) { System.err.println("split is wrong: " + got); System.exit(1); }
    }
}
