package ni;

import static org.junit.Assert.*;
import org.junit.*;

public class RomanTest {
    @Test public void three() { assertEquals("III", Roman.of(3)); }
    @Test public void four() { assertEquals("IV", Roman.of(4)); }
    @Ignore @Test public void fifty() { assertEquals("L", Roman.of(50)); }
}
