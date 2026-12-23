package fx.core;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Disabled;
import org.junit.jupiter.api.Test;

class SlugTest {
  @Test
  void plain() {
    assertEquals("title-one", Slug.of("TITLE One"));
  }

  @Test
  void accents() {
    assertEquals("creme-brulee", Slug.of("Crème brûlée!"));
  }

  @Test
  void trimsAll() {
    assertEquals("a", Slug.of("--a--"));
  }

  @Test
  @Disabled("later")
  void later() {}
}
