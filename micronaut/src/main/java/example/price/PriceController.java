package example.price;

import io.micronaut.context.annotation.Value;
import io.micronaut.http.annotation.Controller;
import io.micronaut.http.annotation.Get;

@Controller("/price")
public class PriceController {
  @Value("${price.vat}")
  double vat;

  public record Price(double net, double gross) {}

  @Get("/{net}")
  public Price gross(double net) {
    return new Price(net, Math.round(net * (100 + vat)) / 100.0);
  }
}
