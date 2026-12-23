package fx;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

public final class App {
  public static void main(String[] args) throws Exception {
    InputStream in = args.length > 0 && args[0].equals("-") ? System.in : App.class.getResourceAsStream("/items.csv");
    if (in == null) {
      System.err.println("items.csv is missing");
      System.exit(78);
    }
    Stock s = new Stock();
    try (var r = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
      for (String l; (l = r.readLine()) != null; ) s.add(l);
    }
    System.out.println(s.report());
  }
}
