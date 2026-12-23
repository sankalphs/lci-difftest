public class A {
  static int sub(int a, int b) { return a + b; }
  public static void main(String[] x) {
    if (sub(3, 1) != 2) throw new IllegalStateException("planted: got " + sub(3, 1));
  }
}
