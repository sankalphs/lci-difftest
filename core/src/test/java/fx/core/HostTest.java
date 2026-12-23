package fx.core;

import static org.junit.jupiter.api.Assertions.*;

import java.nio.charset.Charset;
import java.nio.file.*;
import java.nio.file.attribute.PosixFilePermissions;
import java.time.*;
import org.junit.jupiter.api.Test;

class HostTest {
  @Test
  void zone() {
    assertEquals(LocalDate.of(1970, 1, 1), LocalDateTime.ofInstant(Instant.EPOCH, ZoneId.systemDefault()).toLocalDate());
  }

  @Test
  void charset() {
    assertEquals("UTF-8", Charset.defaultCharset().name());
    assertEquals("UTF-8", System.getProperty("sun.jnu.encoding"));
  }

  @Test
  void noConsole() {
    assertNull(System.console() == null || !System.console().getClass().getName().contains("ProxyingConsole") ? null : "tty");
  }

  @Test
  void home() {
    assertTrue(Files.isWritable(Path.of(System.getProperty("user.home"))));
  }

  @Test
  void umask() throws Exception {
    Path d = Files.createTempDirectory("u");
    Path f = d.resolve("x");
    try (var o = Files.newOutputStream(f)) {
      o.write(1);
    }
    assertEquals("rw-r--r--", PosixFilePermissions.toString(Files.getPosixFilePermissions(f)));
  }

  @Test
  void env() {
    assertEquals("true", System.getenv("CI"));
    assertEquals("true", System.getenv("GITHUB_ACTIONS"));
    assertTrue(Path.of(System.getenv("GITHUB_WORKSPACE")).isAbsolute());
  }
}
