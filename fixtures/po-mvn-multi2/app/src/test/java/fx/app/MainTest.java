package fx.app;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class MainTest {
  @Test
  void greets() throws Exception {
    assertEquals("Zażółć", Main.greet());
  }
}
