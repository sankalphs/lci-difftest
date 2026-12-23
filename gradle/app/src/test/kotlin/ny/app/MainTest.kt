package ny.app

import ny.core.Vec
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test

class MainTest {
    @Test fun text() = assertTrue(describe(Vec(3, -4)).endsWith("norm=7"))
}
