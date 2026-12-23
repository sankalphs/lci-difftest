import static org.junit.Assert.assertEquals;
import org.junit.Test;

public class TotalTest {
    @Test public void total() throws Exception {
        Process p = new ProcessBuilder("sh", "scripts/total.sh", "2", "3").start();
        assertEquals("5", new String(p.getInputStream().readAllBytes()).trim());
    }
}
