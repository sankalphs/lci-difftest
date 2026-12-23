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

  // planted: sharp s is dropped
  @Test
  void sharpS() {
    assertEquals("strasse", Slug.of("Straße"));
  }

  @Test
  @Disabled("later")
  void later() {}
}
