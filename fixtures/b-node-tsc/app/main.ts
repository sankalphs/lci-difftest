// Planted type error: number passed where string is expected.
function shout(s: string): string {
  return s.toUpperCase();
}

const n: number = 42;
var unusedThing = 1;
console.log(shout(n));
