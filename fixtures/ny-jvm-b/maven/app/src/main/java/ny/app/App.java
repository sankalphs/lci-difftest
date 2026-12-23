package ny.app;

import java.util.List;
import java.util.stream.Collectors;

public class App {
    static String line(List<Integer> n) { return n.stream().map(ny.lib.Roman::of).collect(Collectors.joining(" ")); }
    public static void main(String[] a) { System.out.println(line(List.of(1, 2, 3))); }
}
