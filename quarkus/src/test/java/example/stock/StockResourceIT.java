package example.stock;

import io.quarkus.test.junit.QuarkusIntegrationTest;
import io.restassured.RestAssured;
import org.junit.jupiter.api.Test;

@QuarkusIntegrationTest
class StockResourceIT {
  @Test
  void theJarRuns() {
    RestAssured.given().put("/stock/b/1").then().statusCode(200);
  }
}
