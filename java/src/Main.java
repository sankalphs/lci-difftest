import java.util.*;

public class Main {
    static long fib(int n) {
        long a = 0, b = 1;
        for (int i = 0; i < n; i++) { long t = a + b; a = b; b = t; }
        return a;
    }

    public static void main(String[] args) {
        List raw = List.of(0, 1, 10, 50); // planted raw type: -Xlint:all -Werror fails
        for (Object n : raw) System.out.println(n + " " + fib((Integer) n));
    }
}
