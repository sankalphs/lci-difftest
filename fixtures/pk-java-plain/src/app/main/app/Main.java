package app;

import com.sun.net.httpserver.HttpServer;
import geo.shape.Shape;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;

public class Main {
    public static void main(String[] a) throws Exception {
        if (a.length > 0 && a[0].equals("serve")) {
            var s = HttpServer.create(new InetSocketAddress("127.0.0.1", Integer.parseInt(a[1])), 0);
            s.createContext("/area", x -> {
                var q = x.getRequestURI().getQuery().split("x");
                var b = Shape.describe(new Shape.Rect(Double.parseDouble(q[0]), Double.parseDouble(q[1]))).getBytes(StandardCharsets.UTF_8);
                x.sendResponseHeaders(200, b.length);
                try (var o = x.getResponseBody()) { o.write(b); }
            });
            Runtime.getRuntime().addShutdownHook(new Thread(() -> System.out.println("bye")));
            s.start();
            System.out.println("ready");
            return;
        }
        System.out.println("DIFF::enc=" + java.nio.charset.Charset.defaultCharset() + " " + System.getProperty("stdout.encoding") + " console=" + (System.console() != null));
        System.out.println("DIFF::uni=caf\u00e9 \u2713");
        System.out.println("DIFF::sq=" + Shape.describe(new Shape.Rect(2, 2)));
        System.out.println("DIFF::ci=" + Shape.describe(new Shape.Circle(1)));
        if (a.length > 0) System.exit(Integer.parseInt(a[0]));
    }
}
