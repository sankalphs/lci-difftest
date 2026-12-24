package example.app;

import org.junit.jupiter.api.Test;

class BookControllerChecks {
  @Test
  void fails() {
    throw new AssertionError("never runs");
  }
}
