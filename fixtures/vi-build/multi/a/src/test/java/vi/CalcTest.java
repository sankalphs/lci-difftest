package vi;

import static org.junit.Assert.assertEquals;
import org.junit.Test;

public class CalcTest {
    @Test public void adds() { assertEquals(4, Calc.add(2, 2)); }
    @Test public void plantedFailure() { assertEquals("planted", 5, Calc.add(2, 2)); }
}
