package ny.lib;

import java.util.LinkedHashMap;
import java.util.Map;

public final class Roman {
    private static final Map<String, Integer> M = new LinkedHashMap<>();
    static {
        M.put("X", 10); M.put("IX", 9); M.put("V", 5); M.put("IV", 4); M.put("I", 1);
    }
    private Roman() {}
    public static String of(int n) {
        StringBuilder b = new StringBuilder();
        for (Map.Entry<String, Integer> e : M.entrySet()) while (n >= e.getValue()) { b.append(e.getKey()); n -= e.getValue(); }
        return b.toString();
    }
}
