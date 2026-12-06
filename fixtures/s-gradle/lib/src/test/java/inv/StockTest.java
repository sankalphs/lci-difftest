package inv;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

public class StockTest {
    @Test
    public void addTwice() {
        Stock s = new Stock();
        s.add("a", 2);
        s.add("a", 3);
        assertEquals(5, s.count("a"));
    }

    @Test
    public void removeTooMany() {
        Stock s = new Stock();
        s.add("a", 1);
        s.remove("a", 4);
        assertEquals(0, s.count("a"));
    }

    @Test
    public void missing() {
        assertEquals(0, new Stock().count("zz"));
    }
}
