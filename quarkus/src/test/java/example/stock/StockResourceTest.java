package example.stock;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.is;

import io.quarkus.test.junit.QuarkusTest;
import org.junit.jupiter.api.Test;

@QuarkusTest
class StockResourceTest {
  @Test
  void adds() {
    given().put("/stock/a/2").then().statusCode(200);
    given().put("/stock/a/3").then().body("count", is(5)).body("shop", is("test stock"));
  }

  @Test
  void unknown() {
    given().get("/stock/zzz").then().statusCode(404);
  }
}
