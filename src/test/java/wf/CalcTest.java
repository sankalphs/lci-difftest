package wf;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

public class CalcTest {
    @Test
    public void testAdd() {
        assertEquals(5, Calc.add(2, 3));
    }

    @Test
    public void testMul() {
        assertEquals(6, Calc.mul(2, 3));
    }

    @Test
    public void testVersion() {
        assertEquals("1.2.0", Calc.VERSION);
    }
}
