package nb.api;

import java.text.DecimalFormat;
import java.util.*;

public class Codec {
    private static final StringBuilder BUF = new StringBuilder(); // BUG: shared by all threads
    public static String encode(Shape... shapes) {
        BUF.setLength(0);
        for (Shape s : shapes) { BUF.append(s.getClass().getSimpleName()); Thread.yield(); BUF.append(';'); try { Thread.sleep(15); } catch (InterruptedException e) { } }
        return BUF.toString();
    }
    public static String area(Shape s) { return new DecimalFormat("#,##0.00").format(s.area()); }
}
