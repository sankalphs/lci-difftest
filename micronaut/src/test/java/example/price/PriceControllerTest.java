package example.price;

import static org.junit.jupiter.api.Assertions.assertEquals;

import io.micronaut.http.client.HttpClient;
import io.micronaut.http.client.annotation.Client;
import io.micronaut.test.extensions.junit5.annotation.MicronautTest;
import jakarta.inject.Inject;
import org.junit.jupiter.api.Test;

@MicronautTest
class PriceControllerTest {
  @Inject
  @Client("/")
  HttpClient client;

  @Test
  void addsVat() {
    assertEquals("{\"net\":100.0,\"gross\":119.0}", client.toBlocking().retrieve("/price/100"));
  }
}
