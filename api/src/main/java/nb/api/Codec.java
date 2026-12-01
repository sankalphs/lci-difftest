package nb.api;

import java.text.DecimalFormat;
import java.util.*;

public class Codec {
    public static String encode(Shape... shapes) {
        StringBuilder BUF = new StringBuilder();
        for (Shape s : shapes) { BUF.append(s.getClass().getSimpleName()); Thread.yield(); BUF.append(';'); try { Thread.sleep(15); } catch (InterruptedException e) { } }
        return BUF.toString();
    }
    public static String area(Shape s) { return new DecimalFormat("#,##0.00").format(s.area()); }
}
