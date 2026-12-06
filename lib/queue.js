// Planted bug: Promise.withResolvers is node 22+, no fallback.
function deferred() {
  return Promise.withResolvers();
}

function sortedCopy(xs) {
  return xs.toSorted((a, b) => a - b); // node 20+
}

module.exports = { deferred, sortedCopy };
