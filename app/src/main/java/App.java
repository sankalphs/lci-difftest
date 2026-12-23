public class App { public static void main(String[] a) { int p = Price.withTax(200); System.out.println(p); if (p != 238) System.exit(1); } }
