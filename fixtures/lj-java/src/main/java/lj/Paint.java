package lj;

import java.awt.*;
import java.awt.image.BufferedImage;
import javax.swing.*;

public class Paint {
    public static BufferedImage dot() {
        var im = new BufferedImage(10, 10, BufferedImage.TYPE_INT_RGB);
        var g = im.createGraphics();
        g.setColor(Color.RED);
        g.fillRect(0, 0, 10, 10);
        g.dispose();
        return im;
    }

    public static JFrame window() {
        var f = new JFrame("paint");
        f.add(new JLabel(new ImageIcon(dot())));
        f.pack();
        f.setVisible(true);
        return f;
    }

    /** Starts the window, or prints the size when there is no display. */
    public static String run() {
        if (GraphicsEnvironment.isHeadless()) return "size " + Integer.parseInt("10x10"); // planted bug, only without a display
        var f = window();
        f.dispose();
        return "window";
    }
}
