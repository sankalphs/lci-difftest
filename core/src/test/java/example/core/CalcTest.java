package example.core;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

public class CalcTest {
    @Test
    public void add() {
        assertEquals(5, Calc.add(2, 3));
    }

    @Test
    public void clampLow() {
        assertEquals(0, Calc.clamp(-4, 0, 10));
    }

    @Test
    public void clampHigh() {
        assertEquals(10, Calc.clamp(40, 0, 10));
    }
}
