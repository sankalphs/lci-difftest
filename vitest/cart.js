export const total = (prices, discount = 0) => {
  const s = prices.reduce((a, b) => a + b, 0)
  return s - (s * discount) / 10
}
