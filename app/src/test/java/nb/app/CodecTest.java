package nb.app;

import static org.junit.jupiter.api.Assertions.*;
import java.nio.file.*;
import nb.api.*;
import org.junit.jupiter.api.*;

class CodecTest {
    @RepeatedTest(4) void encode() { assertEquals("Box;Circle;", Codec.encode(new Shape.Box(1, 2), new Shape.Circle(1))); }
    @Test void area() { assertEquals("2,500.00", Codec.area(new Shape.Box(1000, 2.5))); }
    @Test void procs() { System.out.println("procs=" + Runtime.getRuntime().availableProcessors()); }
    @Test void home() { assertEquals(System.getenv("HOME"), System.getProperty("user.home")); }
    @Test void zone() { assertEquals(0, java.util.TimeZone.getDefault().getRawOffset()); }
    @Test void order() throws Exception { try (var s = Files.list(Path.of("src/main"))) { assertEquals(2, s.count()); } }
}
