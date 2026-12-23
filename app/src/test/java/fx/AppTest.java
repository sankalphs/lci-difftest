package fx;

import static org.junit.jupiter.api.Assertions.*;

import java.nio.file.*;
import org.junit.jupiter.api.*;

class AppTest {
  @Test
  void stdinIsEmpty() throws Exception {
    assertEquals(-1, System.in.read());
  }

  @Test
  void tmpIsWritable() throws Exception {
    Path p = Files.createTempFile("a", "b");
    assertTrue(Files.isWritable(p));
    Files.delete(p);
  }

  @Test
  void workingDirectoryIsTheProject() {
    assertEquals("app", Path.of("").toAbsolutePath().getFileName().toString());
  }
}
