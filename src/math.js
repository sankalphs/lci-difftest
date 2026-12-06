function add(a, b) {
  return a + b;
}

// Planted bug: adds instead of multiplying.
function mul(a, b) {
  return a + b;
}

module.exports = { add, mul };
