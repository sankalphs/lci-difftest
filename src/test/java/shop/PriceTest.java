package shop;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;

class PriceTest {
  @Test
  void cases() throws Exception {
    for (String line : Files.readAllLines(Path.of("src/test/resources/cases.csv"))) {
      String[] c = line.split(",");
      assertEquals(Integer.parseInt(c[2]), Price.total(Integer.parseInt(c[0]), Integer.parseInt(c[1])));
    }
  }
}
