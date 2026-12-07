// @ts-check
import { slugify } from "@zn/core";
import { percent } from "@zn/utils";

/** @param {string} title @param {number} done */
export function badge(title, done) {
  return `${slugify(title)}:${percent(done)}`;
}
