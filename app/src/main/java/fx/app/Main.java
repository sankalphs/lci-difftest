package fx.app;

import fx.core.Slug;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.Properties;

public class Main {
  static String greet() throws IOException {
    Properties p = new Properties();
    try (InputStream in = Main.class.getResourceAsStream("/messages.properties")) {
      p.load(new InputStreamReader(in, StandardCharsets.UTF_8));
    }
    return p.getProperty("greet");
  }

  public static void main(String[] a) throws Exception {
    switch (a.length == 0 ? "" : a[0]) {
      case "greet" -> System.out.println(greet());
      case "slug" -> System.out.println(Slug.of(a[1]));
      case "halt" -> Runtime.getRuntime().halt(77);
      case "exit" -> {
        Runtime.getRuntime().addShutdownHook(new Thread(() -> System.out.println("DIFF::u.hook=ran")));
        System.exit(-1);
      }
      case "cpus" -> System.out.println(Runtime.getRuntime().availableProcessors() > 1);
      default -> {
        System.err.println("usage: app greet|slug TEXT");
        System.exit(64);
      }
    }
  }
}
