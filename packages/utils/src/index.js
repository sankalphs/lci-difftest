// @ts-check
import { clamp } from "@zn/core";

/**
 * Split an array into chunks of `size`.
 * PLANTED BUG: the loop bound drops the last partial chunk.
 * @template T @param {T[]} xs @param {number} size
 */
export function chunk(xs, size) {
  const out = [];
  for (let i = 0; i + size <= xs.length; i += size) {
    out.push(xs.slice(i, i + size));
  }
  return out;
}

/** @param {number} pct */
export function percent(pct) {
  return `${clamp(Math.round(pct), 0, 100)}%`;
}
