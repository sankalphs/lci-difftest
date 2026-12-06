function add(a, b) {
  return a + b;
}
function mul(a, b) {
  // Planted bug: adds instead of multiplies.
  return a + b;
}
module.exports = { add, mul };
