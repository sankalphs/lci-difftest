package shop;

public class Price {
  public static int total(int cents, int count) {
    int sum = cents * count;
    if (count >= 10) {
      sum = sum - sum / 10;
    }
    return sum;
  }
}
