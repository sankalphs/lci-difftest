package lj;

import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;

class CoreTest {
    @Test void dot() { assertEquals(0xffff0000, Paint.dot().getRGB(1, 1)); }
}
