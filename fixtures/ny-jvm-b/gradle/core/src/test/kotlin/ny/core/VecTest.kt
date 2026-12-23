package ny.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test

class VecTest {
    @Test fun plus() = assertEquals(Vec(4, 6), Vec(1, 2) + Vec(3, 4))
    @Test fun norm() = assertEquals(7, Vec(-3, 4).norm1())
    @Test fun `reset goes home`() = assertEquals(Vec(1, 0), run(Vec(9, 9), listOf(Cmd.Reset, Cmd.Move(Vec(1, 0)))))
}
