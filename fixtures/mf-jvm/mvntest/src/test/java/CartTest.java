import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class CartTest {
    @Test
    void quantity() {
        assertEquals(6, Cart.total(2));
    }
}
