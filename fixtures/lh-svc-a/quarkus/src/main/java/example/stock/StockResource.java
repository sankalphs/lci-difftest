package example.stock;

import jakarta.ws.rs.GET;
import jakarta.ws.rs.NotFoundException;
import jakarta.ws.rs.PUT;
import jakarta.ws.rs.Path;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.eclipse.microprofile.config.inject.ConfigProperty;

@Path("/stock")
public class StockResource {
  private final Map<String, Integer> stock = new ConcurrentHashMap<>();

  @ConfigProperty(name = "shop.name")
  String shop;

  public record Item(String shop, String sku, int count) {}

  @PUT
  @Path("/{sku}/{count}")
  public Item put(String sku, int count) {
    stock.merge(sku, count, Integer::sum);
    return get(sku);
  }

  @GET
  @Path("/{sku}")
  public Item get(String sku) {
    if (!stock.containsKey(sku)) {
      throw new NotFoundException();
    }
    return new Item(shop, sku, stock.get(sku));
  }
}
