public class CalcTest {
    static int failed = 0, passed = 0;

    static void check(String name, boolean ok) {
        if (ok) {
            passed++;
        } else {
            failed++;
            System.out.println("FAIL " + name);
        }
    }

    public static void main(String[] args) {
        check("gcd", Calc.gcd(12, 18) == 6);
        check("lcm", Calc.lcm(4, 6) == 12);
        System.out.println("passed=" + passed);
        System.exit(failed == 0 ? 0 : 1);
    }
}
