import java.nio.file.*;

public class Run {
  public static void main(String[] a) throws Exception {
    System.out.println("DIFF::jv.mode=" + (System.getenv("MODE") == null ? "null" : "[" + System.getenv("MODE") + "]"));
    System.out.println("DIFF::jv.shardenv=" + System.getenv("SHARD"));
    Files.writeString(Path.of("result.json"), "{\"shard\":1,\"ok\":true}");
    Files.writeString(Path.of(System.getenv("GITHUB_STEP_SUMMARY")), "java fine\n", StandardOpenOption.APPEND);
  }
}
