public class PlantedTest {
    public static void main(String[] args) {
        // planted: lcm(0, 0) divides by zero instead of giving 0
        int l = Calc.lcm(0, 0);
        System.out.println("lcm(0,0)=" + l);
        System.exit(l == 0 ? 0 : 1);
    }
}
