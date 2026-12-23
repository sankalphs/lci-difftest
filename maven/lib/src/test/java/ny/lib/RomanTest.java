package ny.lib;

import static org.junit.jupiter.api.Assertions.assertEquals;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;

class RomanTest {
    @Test void small() { assertEquals("VII", Roman.of(7)); }
    @Test @EnabledIfSystemProperty(named = "strict", matches = "true") void nine() { assertEquals("XIX", Roman.of(19)); }
}
