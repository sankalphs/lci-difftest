package calc
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test

class CalcTest {
    @Test fun key() = assertEquals("TITLE", Calc.key("title"))
    @Test fun pct() = assertEquals("12.5", Calc.pct(12.5))
}
