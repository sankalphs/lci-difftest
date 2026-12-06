package example.strings;

import static org.junit.Assert.assertEquals;

import org.junit.Ignore;
import org.junit.Test;

public class TextTest {
    @Test
    public void reverse() {
        assertEquals("cba", Text.reverse("abc"));
    }

    @Test
    public void repeat() {
        assertEquals("xxx", Text.repeat("x", 3));
    }

    @Test
    public void error() {
        Object o = null;
        o.toString();
    }

    @Ignore("not yet")
    @Test
    public void ignored() {}
}
