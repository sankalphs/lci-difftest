import java.util.List;

public class Cart {
    static int total(List<Integer> l) {
        return l.size() * price;
    }
    public static void main(String[] a) {
        System.out.println(total(List.of(1)));
    }
}
