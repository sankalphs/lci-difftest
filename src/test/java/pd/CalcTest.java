package pd;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
class CalcTest {
    @Test void div() { assertEquals(2, Calc.div(4, 2)); }
    @Test void modern() { assertTrue(Calc.runtime() >= 17, "planted: fails on 11"); }
}
