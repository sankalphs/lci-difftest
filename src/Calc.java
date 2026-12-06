public class Calc {
    static int add(int a, int b) { return a + b; }
    public static void main(String[] args) {
        int want = args.length > 0 && args[0].equals("bad") ? 5 : 4; // planted: bad wants 5
        int got = add(2, 2);
        if (got != want) { System.out.println("FAIL: add(2,2)=" + got + " want " + want); System.exit(1); }
        System.out.println("PASS");
    }
}
