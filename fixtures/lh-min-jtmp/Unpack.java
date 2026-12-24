import java.nio.file.Files;
import java.nio.file.Path;

/** Unpacks a native library into the temp folder, as many Java libraries do. */
class Unpack {
  public static void main(String[] args) throws Exception {
    Path dir = Files.createDirectory(Path.of(System.getProperty("java.io.tmpdir"), "lh-native-1.0"));
    Files.writeString(dir.resolve("libshop.so"), "bytes");
    System.out.println("DIFF::unpacked=" + Files.list(dir).count());
  }
}
