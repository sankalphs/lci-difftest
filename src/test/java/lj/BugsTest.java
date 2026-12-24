package lj;

import static org.junit.jupiter.api.Assertions.*;
import java.awt.*;
import java.awt.datatransfer.*;
import java.util.concurrent.*;
import org.junit.jupiter.api.Test;

class BugsTest {
    @Test void window() { var f = Paint.window(); assertTrue(f.isShowing()); f.dispose(); }
    @Test void headlessBranch() { assertNotNull(Paint.run()); }
    @Test void isHeadless() { assertTrue(GraphicsEnvironment.isHeadless()); }      // correct on GitHub
    @Test void robot() throws Exception { new Robot().createScreenCapture(new Rectangle(0, 0, 50, 50)); }
    @Test void clipboard() throws Exception {
        var c = Toolkit.getDefaultToolkit().getSystemClipboard();
        c.setContents(new StringSelection("from the test"), null);
        assertEquals("from the test", c.getData(DataFlavor.stringFlavor));
    }
    @Test void javafx() throws Exception {
        var l = new CountDownLatch(1);
        javafx.application.Platform.startup(l::countDown);
        assertTrue(l.await(20, TimeUnit.SECONDS));
    }
}
