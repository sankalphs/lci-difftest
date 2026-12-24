import static org.junit.jupiter.api.Assertions.assertEquals;
import org.junit.jupiter.api.Test;

class CartTest {
    @Test
    void discount() {
        assertEquals(180, Cart.total(200, 10));
    }

    @Test
    void plain() {
        assertEquals(200, Cart.total(200, 0));
    }
}
