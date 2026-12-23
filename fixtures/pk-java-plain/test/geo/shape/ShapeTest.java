package geo.shape;

import java.lang.annotation.*;
import java.lang.reflect.*;
import java.util.*;

/** Mini test runner: methods with @T; -ea needed for the asserts. */
public class ShapeTest {
    @Retention(RetentionPolicy.RUNTIME) @interface T { String group() default "unit"; }

    @T void rect() { assert new Shape.Rect(2, 3).area() == 6 : "area"; }
    @T void negative() { try { new Shape.Rect(-1, 1); } catch (IllegalArgumentException e) { return; } assert false; }
    @T void resource() throws Exception { try (var in = ShapeTest.class.getResourceAsStream("/expected.txt")) { assert new String(in.readAllBytes()).equals("square 4.00\n"); } }
    @T(group = "planted") void locale() { var o = Locale.getDefault(); Locale.setDefault(Locale.GERMANY); try { assert Shape.describe(new Shape.Circle(1)).equals("circle 3.14") : Shape.describe(new Shape.Circle(1)); } finally { Locale.setDefault(o); } }
    @T(group = "planted") void npe() { Shape s = null; Shape.describe(s); }

    public static void main(String[] a) throws Exception {
        boolean ea = false; assert ea = true;
        var groups = new HashSet<>(List.of(a.length > 0 ? a[0].split(",") : new String[] {"unit"}));
        int ok = 0; var bad = new TreeMap<String, String>();
        for (Method m : ShapeTest.class.getDeclaredMethods()) {
            var t = m.getAnnotation(T.class);
            if (t == null || !groups.contains(t.group())) continue;
            try { m.invoke(new ShapeTest()); ok++; }
            catch (InvocationTargetException e) { bad.put(m.getName(), e.getCause().getClass().getSimpleName() + ":" + (e.getCause() instanceof AssertionError ? e.getCause().getMessage() : "")); }
        }
        System.out.println("DIFF::t_" + String.join("_", new TreeSet<>(groups)) + "=ok " + ok + " bad " + bad + " ea " + ea);
        if (!bad.isEmpty()) throw new AssertionError(bad.size() + " failed");
    }
}
