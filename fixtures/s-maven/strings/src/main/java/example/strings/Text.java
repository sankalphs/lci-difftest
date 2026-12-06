package example.strings;

public final class Text {
    private Text() {}

    // planted bug: reverses only the first half
    public static String reverse(String s) {
        StringBuilder b = new StringBuilder(s.substring(0, s.length() / 2)).reverse();
        return b.append(s.substring(s.length() / 2)).toString();
    }

    public static String repeat(String s, int n) {
        return s.repeat(Math.max(0, n));
    }
}
