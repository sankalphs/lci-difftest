const add = (a, b) => a - b; // planted bug
if (add(2, 2) !== 4) {
  console.error("add is wrong");
  process.exit(3);
}
