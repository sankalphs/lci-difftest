import { test } from "node:test";
import { strict as assert } from "node:assert";
import { subtotal, discount, tax } from "../src/cart.js";

test("subtotal", () => {
  assert.equal(subtotal([{ sku: "a", qty: 2, price: 3 }]), 6);
});

test("discount", () => {
  assert.equal(discount(100, "SAVE10"), 90);
});

test("tax", () => {
  assert.equal(tax(10.4), 2.08);
});
