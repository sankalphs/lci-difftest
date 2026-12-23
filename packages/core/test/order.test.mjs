import assert from "node:assert/strict";
import { test } from "node:test";
import { day, order } from "../dist/index.js";

test("orders dependencies first", () => {
  assert.deepEqual(order([{ id: "b", deps: ["a"] }, { id: "a", deps: [] }]), ["a", "b"]);
});
test("cycle throws", () => {
  assert.throws(() => order([{ id: "a", deps: ["b"] }, { id: "b", deps: ["a"] }]), /cycle/);
});
test("day is in local time", () => {
  assert.equal(day(new Date("2024-03-10T23:30:00Z")), process.env.TZ === "Asia/Tokyo" ? "2024-03-11" : "2024-03-10");
});
