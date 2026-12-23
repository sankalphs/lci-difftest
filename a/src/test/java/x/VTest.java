package x;

import static org.junit.Assert.*;

import org.junit.Test;

public class VTest {
  @Test
  public void feature() {
    assertEquals(Integer.getInteger("want", 17).intValue(), V.feature());
  }

  @Test
  public void first() throws Exception {
    assertEquals("a", V.first(java.util.List.of("a", "b")));
  }

  @Test
  public void exitCode() {
    if (System.getenv("VM_EXIT") != null) System.exit(5);
    if (System.getenv("VM_CRASH") != null) Runtime.getRuntime().halt(134);
  }
}
