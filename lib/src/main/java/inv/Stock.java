package inv;

import java.util.HashMap;
import java.util.Map;

public class Stock {
    private final Map<String, Integer> items = new HashMap<>();

    public void add(String sku, int n) {
        items.merge(sku, n, Integer::sum);
    }

    // planted bug: removing more than available goes negative
    public void remove(String sku, int n) {
        items.merge(sku, -n, Integer::sum);
    }

    public int count(String sku) {
        return items.getOrDefault(sku, 0);
    }
}
