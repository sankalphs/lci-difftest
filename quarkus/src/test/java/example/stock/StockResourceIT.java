package example.stock;

import static org.junit.jupiter.api.Assertions.fail;

import org.junit.jupiter.api.Test;

class StockResourceIT {
  @Test
  void needsDocker() {
    fail("no docker compose stack");
  }
}
