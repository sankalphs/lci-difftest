package calc

import kotlin.test.Test
import kotlin.test.assertEquals

class CalcTest {
    @Test
    fun addWorks() = assertEquals(5, add(2, 3))

    @Test
    fun mulWorks() = assertEquals(6, mul(2, 3))

    @Test
    fun planted() {
        if (System.getenv("PLANT") == "1") {
            assertEquals(5, add(2, 2)) // planted failure
        }
    }
}
