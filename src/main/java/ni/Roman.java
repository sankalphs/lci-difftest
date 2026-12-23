package ni;

public class Roman {
    public static String of(int n) {
        int[] v = {10, 9, 5, 1};
        String[] s = {"X", "IX", "V", "I"};
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < v.length; i++) while (n >= v[i]) { b.append(s[i]); n -= v[i]; }
        return b.toString();
    }
}
