import java.awt.GraphicsEnvironment;
import javax.swing.*;

public class Show {
    public static void main(String[] a) {
        if (GraphicsEnvironment.isHeadless()) { System.out.println("text " + a[0]); return; }   // planted bug: no argument is given
        var f = new JFrame("report"); f.setSize(200, 100); f.setVisible(true); f.dispose();
    }
}
