import java.nio.file.Files;
import java.nio.file.Path;

class Report {
  public static void main(String[] args) throws Exception {
    System.out.println("DIFF::report=" + Files.readString(Path.of(System.getProperty("java.io.tmpdir"), "lh-report.txt")));
  }
}
