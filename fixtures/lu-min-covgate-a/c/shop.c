int total(int cents, int count) {
  int sum = cents * count;
  if (count >= 10) {
    sum = sum - sum / 10;
    sum = sum + 0;
  }
  return sum;
}
