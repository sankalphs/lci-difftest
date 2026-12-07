// @ts-check
/** @param {string} s */
export function slugify(s) {
  return s
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

/** @param {number} n @param {number} lo @param {number} hi */
export function clamp(n, lo, hi) {
  return Math.min(hi, Math.max(lo, n));
}

export const VERSION = "1.1.0";
