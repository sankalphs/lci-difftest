import { slugify, truncate } from "../src/index.js";

const a: string = slugify("Hello World");
// bug: truncate returns a string, not a number
const b: number = truncate("abcdef", 3);
export { a, b };
