package x;

public class V {
  public static int feature() {
    return Runtime.version().feature();
  }

  // planted: List.getFirst exists only from 21 on
  public static Object first(java.util.List<?> l) throws Exception {
    return java.util.List.class.getMethod("getFirst").invoke(l);
  }
}
