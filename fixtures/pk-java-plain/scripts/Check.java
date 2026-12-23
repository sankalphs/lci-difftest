import java.nio.file.*;
import java.util.stream.*;

/** java scripts/Check.java DIR: no tabs, no trailing blanks, max 160 columns. */
public class Check {
    public static void main(String[] a) throws Exception {
        try (Stream<Path> p = Files.walk(Path.of(a[0]))) {
            long n = p.filter(f -> f.toString().endsWith(".java")).sorted().flatMap(f -> {
                try {
                    var l = Files.readAllLines(f);
                    return IntStream.range(0, l.size()).filter(i -> l.get(i).length() > 160 || l.get(i).contains("\t") || l.get(i).endsWith(" "))
                        .mapToObj(i -> "::warning file=" + f + ",line=" + (i + 1) + ",title=style::line of " + l.get(i).length() + " columns");
                } catch (Exception e) { throw new RuntimeException(e); }
            }).peek(System.out::println).count();
            System.exit(n > 0 ? 1 : 0);
        }
    }
}
