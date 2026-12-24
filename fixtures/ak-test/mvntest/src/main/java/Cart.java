public class Cart {
    static int total(int sum, int discount) {
        return sum - sum * discount / 10;
    }
}
