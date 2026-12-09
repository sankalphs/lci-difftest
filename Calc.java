public class Calc {
    static int add(int a, int b) { return a - b; } // planted bug

    public static void main(String[] args) {
        if (add(2, 2) != 4) {
            System.err.println("add is wrong");
            System.exit(4);
        }
    }
}
