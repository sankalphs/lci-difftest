import java.io.*;
public class Srv { static synchronized void ev(String s) { try (FileWriter w = new FileWriter(System.getenv("RUNNER_TEMP") + "/jev", true)) { w.write(s + "\n"); } catch (IOException e) { throw new RuntimeException(e); } }
  public static void main(String[] a) throws Exception { Runtime.getRuntime().addShutdownHook(new Thread(() -> { ev("hook"); try { Thread.sleep(3000); } catch (InterruptedException e) {} ev("hookend"); })); ev("start"); Thread.sleep(200000); } }
