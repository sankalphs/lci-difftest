package fx

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Test

class StockTest {
    @Test
    fun mean() = assertEquals(1.5, Stock().add("a,1").add("b,2").mean())

    // planted: depends on the default locale of the JVM
    @Test
    fun report() = assertEquals("a     |  1.0", Stock().add("a,1").report())

    @Test
    fun `bad number`() {
        assertThrows(NumberFormatException::class.java) { Stock().add("a,x") }
    }

    // planted: needs the test before it
    @Test
    fun shared1() {
        Stock.shared.add("x,1")
        assertEquals(1, Stock.count())
    }

    @Test
    fun shared2() = assertEquals(1, Stock.count())
}
