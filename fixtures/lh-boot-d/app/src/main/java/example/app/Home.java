package example.app;

public class Home {
  static String dir() {
    String h = System.getenv("LIBRARY_HOME");
    if (h == null) {
      return "/srv";
    }
    if (h.endsWith("/")) {
      return h;
    }
    h = h.trim();
    h = h.replace("//", "/");
    h = h.toLowerCase();
    return h + "/";
  }
}
