import { add } from "@repo/math";
export const total = (xs: number[]): number => xs.reduce(add, 0);
console.log(`total ${total([1, 2])} ${process.env.BUILD_NAME ?? "none"} ${process.env.SECRET_KEY ?? "strict"}`);
