import java.util.List;

public class Main {
    // planted: records need Java 16+, var needs Java 10+
    record Point(int x, int y) {}

    public static void main(String[] args) {
        var pts = List.of(new Point(1, 2), new Point(3, 4));
        int sum = 0;
        for (var p : pts) {
            sum += p.x() + p.y();
        }
        System.out.println("DIFF::sum=" + sum);
    }
}
