package ny.app;

import static org.junit.jupiter.api.Assertions.assertEquals;
import java.util.List;
import java.util.Properties;
import org.junit.jupiter.api.Test;

class AppTest {
    @Test void line() { assertEquals("IV V", App.line(List.of(4, 5))); }
    @Test void channel() throws Exception {
        Properties p = new Properties();
        p.load(App.class.getResourceAsStream("/app.properties"));
        assertEquals("stable", p.getProperty("channel"));
    }
}
